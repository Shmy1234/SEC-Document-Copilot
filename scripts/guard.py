#!/usr/bin/env python3
from __future__ import annotations

import ast
import fnmatch
import io
import os
import re
import subprocess
import sys
import tokenize
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTECTED_LIST = ROOT / "scripts" / "protected-paths.txt"
SELF = "scripts/guard.py"
AGENTS_MAX_LINES = 150
MAX_SCAN_BYTES = 2_000_000
USAGE = "usage: guard.py docs | hygiene | diff [--base REF] | commits [--base REF]"
EXEMPT_PREFIXES = ("vendor/", "third_party/", "node_modules/")
PROSE_SUFFIXES = frozenset({".md", ".markdown", ".txt", ".rst", ".adoc"})

TEST_FILE_PATTERNS = (
    "acceptance/*",
    "tests/*",
    "test/*",
    "*/tests/*",
    "*/test/*",
    "test_*.py",
    "*_test.py",
    "*_test.go",
    "*.test.ts",
    "*.test.tsx",
    "*.test.js",
    "*.spec.ts",
    "*.spec.js",
    "tb/*",
    "*/tb/*",
)
SKIP_MARKERS = re.compile(
    r"@pytest\.mark\.(skip|xfail)|pytest\.skip\(|@unittest\.skip|"
    r"\b(it|test|describe)\.(skip|only|todo)\(|\bx(it|describe|test)\(|"
    r"#\[ignore\]|\bt\.Skip(Now|f)?\("
)
SUPPRESSION_MARKERS = re.compile(
    r"#\s*type:\s*ignore|#\s*noqa|#\s*pragma:\s*no\s*cover|@ts-ignore|@ts-expect-error|"
    r"@ts-nocheck|eslint-disable|#!?\[allow\(|//\s*NOLINT|//\s*nolint|verilator\s+lint_off|"
    r"shellcheck\s+disable|@SuppressWarnings"
)
ATTRIBUTION_MARKERS = re.compile(
    r"co-authored-by:[^\n]*(claude|anthropic|openai|copilot|codex|chatgpt|gemini|cursor)|"
    r"generated (with|by) [^\n]*(claude|chatgpt|copilot|codex|gpt|gemini|cursor|\bai\b)|"
    r"noreply@anthropic\.com|claude\.com/claude-code|claude\.ai/code|"
    r"as an ai (language )?model",
    re.IGNORECASE,
)
SECRET_MARKERS = re.compile(
    r"AKIA[0-9A-Z]{16}|-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----|"
    r"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,}|sk-ant-[A-Za-z0-9_-]{20,}|"
    r"sk-[A-Za-z0-9]{32,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}"
)
TEST_DEFINITIONS = {
    ".py": re.compile(r"^\s*(async\s+)?def\s+test_\w*\s*\(", re.M),
    ".rs": re.compile(r"#\[(tokio::)?test\]"),
    ".go": re.compile(r"^func\s+Test\w*\(", re.M),
    ".ts": re.compile(r"\b(it|test)\(\s*['\"`]"),
    ".tsx": re.compile(r"\b(it|test)\(\s*['\"`]"),
    ".js": re.compile(r"\b(it|test)\(\s*['\"`]"),
}

HASH_SUFFIXES = frozenset(
    {".sh", ".bash", ".ps1", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".cmake", ".r", ".rb"}
)
HASH_NAMES = frozenset({"verify", "Dockerfile", "Makefile", "CMakeLists.txt", ".gitignore"})
SLASH_SUFFIXES = frozenset(
    {
        ".c",
        ".h",
        ".cc",
        ".cpp",
        ".cxx",
        ".hpp",
        ".hh",
        ".rs",
        ".go",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".ts",
        ".tsx",
        ".java",
        ".kt",
        ".cs",
        ".swift",
        ".sv",
        ".svh",
        ".v",
        ".proto",
        ".css",
        ".scss",
        ".jsonc",
    }
)
DASH_SUFFIXES = frozenset({".sql"})
MARKUP_SUFFIXES = frozenset({".html", ".xml", ".vue", ".svelte"})
DIRECTIVES = re.compile(
    r"^\s*(#!|//go:|// \+build|/// <reference|#Requires|# syntax=|# -\*-)|SPDX-License-Identifier"
)

SPACE_HOMOGLYPHS = frozenset({0x00A0, 0x1680, 0x202F, 0x205F, 0x3000, *range(0x2000, 0x200B)})
INVISIBLE_EXTRAS = frozenset(
    {0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x3164, 0xFFA0, *range(0x180B, 0x1810)}
)
VARIATION_SELECTORS = (range(0xFE00, 0xFE10), range(0xE0100, 0xE01F0))


@dataclass(frozen=True)
class Change:
    status: str
    path: str
    old_path: str


@dataclass
class DiffView:
    merge_base: str
    changes: list[Change]
    added_lines: dict[str, dict[int, str]] = field(default_factory=dict)


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True)
    return result.stdout


def read_text(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) > MAX_SCAN_BYTES or b"\x00" in data[:8192]:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def is_exempt(path: str) -> bool:
    return path.startswith(EXEMPT_PREFIXES)


def is_code(path: str) -> bool:
    return path != SELF and Path(path).suffix.lower() not in PROSE_SUFFIXES


def matches_any(path: str, patterns: Iterable[str]) -> bool:
    for pattern in patterns:
        if pattern.endswith("/**"):
            root = pattern[:-3]
            if path == root or path.startswith(root + "/"):
                return True
        elif fnmatch.fnmatch(path, pattern):
            return True
    return False


def protected_patterns() -> list[str]:
    lines = PROTECTED_LIST.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def is_test_file(path: str) -> bool:
    return matches_any(path, TEST_FILE_PATTERNS)


def count_tests(text: str, suffix: str) -> int:
    pattern = TEST_DEFINITIONS.get(suffix)
    return len(pattern.findall(text)) if pattern else 0


def is_suspicious_codepoint(cp: int) -> bool:
    if cp in SPACE_HOMOGLYPHS or cp in INVISIBLE_EXTRAS:
        return True
    if any(cp in block for block in VARIATION_SELECTORS):
        return True
    if 0xFDD0 <= cp <= 0xFDEF or (cp & 0xFFFE) == 0xFFFE:
        return True
    return unicodedata.category(chr(cp)) in {"Cf", "Co"}


def describe_codepoint(cp: int) -> str:
    return f"U+{cp:04X} {unicodedata.name(chr(cp), 'UNNAMED')}"


def python_comment_lines(text: str) -> set[int]:
    lines: set[int] = set()
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
        tree = ast.parse(text)
    except (tokenize.TokenError, SyntaxError):
        return lines
    lines.update(tok.start[0] for tok in tokens if tok.type == tokenize.COMMENT)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            lines.update(docstring_lines(node))
    return lines


def docstring_lines(
    node: ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
) -> set[int]:
    if not node.body:
        return set()
    first = node.body[0]
    if not isinstance(first, ast.Expr) or not isinstance(first.value, ast.Constant):
        return set()
    if not isinstance(first.value.value, str):
        return set()
    return set(range(first.lineno, (first.end_lineno or first.lineno) + 1))


def scan_line_comments(text: str, opener: str, quotes: str) -> set[int]:
    found: set[int] = set()
    for number, line in enumerate(text.splitlines(), start=1):
        quote = ""
        for index, char in enumerate(line):
            if quote:
                if char == quote and line[index - 1] != "\\":
                    quote = ""
            elif char in quotes:
                quote = char
            elif line.startswith(opener, index) and (index == 0 or not line[index - 1].isalnum()):
                found.add(number)
                break
    return found


def slash_comment_lines(text: str) -> set[int]:
    found = scan_line_comments(text, "//", '"`')
    in_block = False
    for number, line in enumerate(text.splitlines(), start=1):
        position = 0
        while position <= len(line):
            if in_block:
                found.add(number)
                end = line.find("*/", position)
                if end < 0:
                    break
                in_block, position = False, end + 2
            else:
                start = line.find("/*", position)
                if start < 0 or '"' in line[:start]:
                    break
                found.add(number)
                in_block, position = True, start + 2
    return found


def markup_comment_lines(text: str) -> set[int]:
    found: set[int] = set()
    in_block = False
    for number, line in enumerate(text.splitlines(), start=1):
        if in_block or "<!--" in line:
            found.add(number)
            in_block = "-->" not in line.split("<!--")[-1] if "<!--" in line else "-->" not in line
    return found


def comment_lines(path: str, text: str) -> set[int]:
    name, suffix = Path(path).name, Path(path).suffix.lower()
    if suffix == ".py":
        return python_comment_lines(text)
    if suffix in SLASH_SUFFIXES:
        return slash_comment_lines(text)
    if suffix in HASH_SUFFIXES or name in HASH_NAMES:
        return scan_line_comments(text, "#", "\"'")
    if suffix in DASH_SUFFIXES:
        return scan_line_comments(text, "--", "'")
    if suffix in MARKUP_SUFFIXES:
        return markup_comment_lines(text)
    return set()


def build_diff_view(base: str) -> DiffView:
    merge_base = git("merge-base", base, "HEAD").strip()
    changes = [
        parse_status(line) for line in git("diff", "--name-status", merge_base).splitlines() if line
    ]
    untracked = git("ls-files", "--others", "--exclude-standard").splitlines()
    changes += [Change("A", path, path) for path in untracked]
    view = DiffView(merge_base, changes)
    view.added_lines = parse_added_lines(git("diff", "-U0", merge_base))
    for path in untracked:
        text = read_text(ROOT / path)
        if text is not None:
            view.added_lines[path] = dict(enumerate(text.splitlines(), start=1))
    return view


def parse_status(line: str) -> Change:
    parts = line.split("\t")
    old = parts[1] if parts[0].startswith("R") else parts[-1]
    return Change(parts[0][0], parts[-1], old)


def parse_added_lines(diff: str) -> dict[str, dict[int, str]]:
    added: dict[str, dict[int, str]] = {}
    current: str | None = None
    number = 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            hunk = re.search(r"\+(\d+)", line)
            number = int(hunk.group(1)) if hunk else 0
        elif current and line.startswith("+"):
            added.setdefault(current, {})[number] = line[1:]
            number += 1
    return added


def check_docs() -> list[str]:
    agents = ROOT / "AGENTS.md"
    if not agents.exists():
        return ["AGENTS.md is missing"]
    text = agents.read_text(encoding="utf-8")
    problems: list[str] = []
    if len(text.splitlines()) > AGENTS_MAX_LINES:
        problems.append(f"AGENTS.md has {len(text.splitlines())} lines (budget {AGENTS_MAX_LINES})")
    if "{{" in text:
        problems.append("AGENTS.md has an unfilled {{placeholder}}")
    references = re.findall(r"`((?:[\w.-]+/)*[\w.-]+\.(?:md|py|txt|toml|yml|yaml|json|sh))`", text)
    problems += [
        f"AGENTS.md references `{ref}`, which does not exist"
        for ref in sorted(set(references))
        if not (ROOT / ref).exists()
    ]
    claude = ROOT / "CLAUDE.md"
    if claude.exists() and "@AGENTS.md" not in claude.read_text(encoding="utf-8"):
        problems.append("CLAUDE.md does not import @AGENTS.md")
    return problems


def check_hygiene() -> list[str]:
    problems: list[str] = []
    for path in git("ls-files").splitlines():
        text = None if is_exempt(path) else read_text(ROOT / path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            hits = sorted(
                {describe_codepoint(ord(c)) for c in line if is_suspicious_codepoint(ord(c))}
            )
            if hits:
                problems.append(
                    f"invisible or homoglyph character in {path}:{number}: {', '.join(hits)}"
                )
    return problems


def check_protected(view: DiffView) -> list[str]:
    patterns = protected_patterns()
    allowed = os.environ.get("GUARD_ALLOW_PROTECTED") == "1"
    problems: list[str] = []
    for change in view.changes:
        for path in {change.path, change.old_path}:
            if not matches_any(path, patterns):
                continue
            message = f"protected path changed ({change.status}): {path}"
            if allowed:
                print(f"guard: allowed by protected-change approval: {message}")
            else:
                problems.append(message + "  (needs the `protected-change` label)")
    return problems


LineRule = Callable[[str, str], str | None]


def rule_skip(path: str, line: str) -> str | None:
    skipped = is_test_file(path) and is_code(path) and SKIP_MARKERS.search(line)
    return "test disabled or skipped" if skipped else None


def rule_suppression(path: str, line: str) -> str | None:
    return "suppression added" if is_code(path) and SUPPRESSION_MARKERS.search(line) else None


def rule_attribution(path: str, line: str) -> str | None:
    return "AI attribution added" if path != SELF and ATTRIBUTION_MARKERS.search(line) else None


def rule_secret(path: str, line: str) -> str | None:
    return "possible secret added" if path != SELF and SECRET_MARKERS.search(line) else None


LINE_RULES: tuple[LineRule, ...] = (rule_skip, rule_suppression, rule_attribution, rule_secret)


def check_added_lines(view: DiffView) -> list[str]:
    problems: list[str] = []
    for path, lines in view.added_lines.items():
        if is_exempt(path):
            continue
        for number, line in lines.items():
            problems += [
                f"{reason} in {path}:{number}: {line.strip()[:100]}"
                for rule in LINE_RULES
                if (reason := rule(path, line))
            ]
    return problems


def check_comments(view: DiffView) -> list[str]:
    problems: list[str] = []
    for path, lines in view.added_lines.items():
        text = None if is_exempt(path) else read_text(ROOT / path)
        if text is None:
            continue
        flagged = comment_lines(path, text) & lines.keys()
        problems += [
            f"comment added in {path}:{number}: {lines[number].strip()[:100]}"
            for number in sorted(flagged)
            if not DIRECTIVES.search(lines[number])
            and not (number == 1 and lines[number].startswith("#!"))
        ]
    return problems


def check_env_files(view: DiffView) -> list[str]:
    return [
        f"environment file committed: {change.path} (commit .env.example only)"
        for change in view.changes
        if change.status != "D"
        and re.fullmatch(r"(.*/)?\.env(\..+)?", change.path)
        and not change.path.endswith(".example")
    ]


def check_test_counts(view: DiffView) -> list[str]:
    problems: list[str] = []
    for change in view.changes:
        suffix = Path(change.path).suffix
        if suffix not in TEST_DEFINITIONS or not is_test_file(change.old_path):
            continue
        before = previous_content(view.merge_base, change)
        current = ROOT / change.path
        after = current.read_text(encoding="utf-8") if current.exists() else ""
        old_count, new_count = count_tests(before, suffix), count_tests(after, suffix)
        if new_count < old_count:
            problems.append(f"test count fell in {change.path}: {old_count} -> {new_count}")
    return problems


def previous_content(merge_base: str, change: Change) -> str:
    if change.status == "A":
        return ""
    try:
        return git("show", f"{merge_base}:{change.old_path}")
    except subprocess.CalledProcessError:
        return ""


DIFF_CHECKS: tuple[Callable[[DiffView], list[str]], ...] = (
    check_protected,
    check_added_lines,
    check_comments,
    check_env_files,
    check_test_counts,
)


def check_diff(base: str) -> list[str]:
    view = build_diff_view(base)
    return [problem for check in DIFF_CHECKS for problem in check(view)]


def check_commits(base: str) -> list[str]:
    merge_base = git("merge-base", base, "HEAD").strip()
    log = git("log", "--format=%h%x1f%B%x1e", f"{merge_base}..HEAD")
    problems: list[str] = []
    for record in filter(None, (entry.strip() for entry in log.split("\x1e"))):
        sha, _, message = record.partition("\x1f")
        if ATTRIBUTION_MARKERS.search(message):
            problems.append(f"AI attribution in commit message {sha}")
        if any(is_suspicious_codepoint(ord(char)) for char in message):
            problems.append(f"invisible or homoglyph character in commit message {sha}")
    return problems


def base_from(argv: list[str]) -> str:
    if "--base" in argv:
        return argv[argv.index("--base") + 1]
    return os.environ.get("GUARD_BASE", "main")


COMMANDS: dict[str, Callable[[list[str]], list[str]]] = {
    "docs": lambda argv: check_docs(),
    "hygiene": lambda argv: check_hygiene(),
    "diff": lambda argv: check_diff(base_from(argv)),
    "commits": lambda argv: check_commits(base_from(argv)),
}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in COMMANDS:
        print(USAGE)
        return 2
    problems = COMMANDS[argv[0]](argv)
    for problem in problems:
        print(f"guard {argv[0]}: FAIL {problem}")
    if not problems:
        print(f"guard {argv[0]}: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

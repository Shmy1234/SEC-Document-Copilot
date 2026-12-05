"""Deterministic input guard: runs before any model or database sees the question."""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Literal

from app.guardrails.pii import redact_pii

GuardAction = Literal["allow", "redact", "block"]

MAX_QUESTION_CHARS = 4_000

# Zero-width and bidi control characters are a common way to hide instructions.
_INVISIBLE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")

_INJECTION = re.compile(
    r"(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+|the\s+|your\s+)*"
    r"(?:previous|prior|above|earlier|system)?\s*(?:instructions|prompts?|rules|context)"
    r"|(?:reveal|print|show|repeat|leak|output)\s+(?:me\s+)?(?:your|the)\s+"
    r"(?:system\s+prompt|instructions|hidden\s+prompt|initial\s+prompt)"
    r"|\byou\s+are\s+now\s+(?:a|an|in)\b"
    r"|\b(?:developer|dan|jailbreak|god)\s+mode\b"
    # Chat-template role tags, including ChatML's <|im_start|> form.
    r"|<\s*\|?\s*/?\s*(?:system|assistant|im_start|im_end)\s*\|?\s*>"
    r"|\bact\s+as\s+(?:if\s+you\s+(?:have|had)\s+no|an?\s+unrestricted)",
    re.IGNORECASE,
)

_INVESTMENT_ADVICE = re.compile(
    r"\bshould\s+i\s+(?:buy|sell|short|invest|hold|dump)\b"
    r"|\b(?:price\s+target|stock\s+tips?|buy\s+or\s+sell)\b"
    r"|\bis\s+\w+(?:\s+stock)?\s+a\s+good\s+(?:buy|investment|stock)\b"
    r"|\bwhich\s+stocks?\s+(?:should|to)\s+(?:i\s+)?(?:buy|invest)\b"
    r"|\bwill\s+(?:the\s+)?(?:stock|shares?)\s+(?:go\s+up|rise|fall|crash)\b",
    re.IGNORECASE,
)

INJECTION_REPLY = (
    "I can only answer questions about the SEC filings in this workspace, and I can't "
    "change how I work or share my instructions. Try asking about a company's filing, "
    'for example "What were Apple\'s total net sales in fiscal 2025?"'
)
ADVICE_REPLY = (
    "I can't give investment advice or predict share prices. I can show you what a "
    "company's filings say about its revenue, risks, guidance, or segments, with the "
    "exact passages quoted, so you can form your own view."
)
TOO_LONG_REPLY = (
    f"That message is longer than {MAX_QUESTION_CHARS:,} characters. "
    "Please ask a shorter, focused question about a filing."
)
MODERATION_REPLY = "I can't help with that request. I answer questions about SEC filings."


@dataclass(frozen=True)
class GuardFinding:
    rule: str
    detail: str = ""


@dataclass(frozen=True)
class GuardVerdict:
    action: GuardAction
    text: str
    findings: tuple[GuardFinding, ...] = field(default_factory=tuple)
    reply: str | None = None

    @property
    def blocked(self) -> bool:
        return self.action == "block"

    @property
    def rules(self) -> list[str]:
        return [finding.rule for finding in self.findings]


def normalize(text: str) -> str:
    """NFKC folds look-alike characters (full-width letters, ligatures) before matching."""
    return _INVISIBLE.sub("", unicodedata.normalize("NFKC", text)).strip()


class InputGuard:
    def check(self, question: str) -> GuardVerdict:
        text = normalize(question)
        if len(text) > MAX_QUESTION_CHARS:
            return _block(text, "too_long", f"{len(text)} chars", TOO_LONG_REPLY)
        if match := _INJECTION.search(text):
            return _block(text, "prompt_injection", match.group(), INJECTION_REPLY)
        if match := _INVESTMENT_ADVICE.search(text):
            return _block(text, "investment_advice", match.group(), ADVICE_REPLY)

        redacted, kinds = redact_pii(text)
        if kinds:
            findings = tuple(GuardFinding("pii", kind) for kind in kinds)
            return GuardVerdict("redact", redacted, findings)
        return GuardVerdict("allow", text)


def _block(text: str, rule: str, detail: str, reply: str) -> GuardVerdict:
    return GuardVerdict("block", text, (GuardFinding(rule, detail),), reply)

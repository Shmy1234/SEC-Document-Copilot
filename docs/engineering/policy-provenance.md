# Policy: provenance and text hygiene

Owner decision (2026-12-08): the project repositories carry no watermarks and no trace of AI tooling in their content or history from this date. Existing history is not rewritten.

1. **No AI attribution** in files, commit messages or PR text: no `Co-Authored-By` trailers naming an AI tool, no "Generated with ..." lines, no tool links. **[enforced: `guard.py diff` on added lines, `guard.py commits` on PR commits]**
2. **No invisible or homoglyph characters** in any tracked text file or commit message: Unicode format characters (category Cf, including zero-width characters, bidi controls and tag characters), private-use characters, variation selectors, noncharacters, Hangul and Khmer fillers, and non-ASCII space look-alikes. **[enforced: `guard.py hygiene` on every tracked file, every verify run]**
3. **Cleaning.** When the check fails, the owner cleans the file with the factory's vendored cleaner (run from the workspace root, not from inside a project), then re-runs verify:
   `python .factory/verification/scripts/scan_marks.py --fix <repo>`
   The cleaner is the Layer A text scrubber of guillaumemeyer/watermarks-remover (MIT), pinned in `verification/vendor/watermarks-remover/PINNED_COMMIT`, read before first use, stdlib only, no network. It is a factory tool and is not copied into project repositories.
4. **Agent files stay.** `AGENTS.md`, `CLAUDE.md` and `.claude/` remain in the repositories because agents and Codespaces need them; they contain instructions, not attribution.
5. **Scope.** This policy covers text. Binary assets (images, PDFs, media) added later are stripped of metadata before commit (for example with `exiftool -all=`), recorded in the PR.

# PROGRESS

## v5 video replay

- Added clearly labeled simulated replay cases for Instant, Direct and Deep research alongside the four unchanged evaluation recordings. Deep research shows three scripted synthesis steps and opens two existing filing excerpts with unique citation indices.
- No-search routes explain that retrieval is unnecessary instead of showing a missing-evidence refusal. The original grounding failure and missing-evidence recordings remain intact.
- Updated the 1440 px recording click path in `docs/video-notes.md`. The Measured results panel, generated JSON and `scripts/results.mjs` remain unchanged.
- Verified frontend production build and ESLint, 45 Vitest tests in 6 files, 9 Node script tests including evaluation fixture and results parity, and docs, hygiene and diff guards against `origin/main`.
- `./verify --fast` still cannot execute backend sync, format, lint or tests because `uv` is missing on PATH. Frontend checks use the installed pnpm and Node tools. No backend files changed.

## v4

- The replay has pause, step and reset controls over its simulated 900 ms delay. Playback pauses when the controls leave view or the tab is hidden. Under reduced motion it shows the result at once. A pointer-opened excerpt settles over 200 ms. See [docs/design/motion.md](docs/design/motion.md).
- Each replay result shows the recorded router path. The withheld notice says what the grounding check verifies.
- A Measured results panel shows answer accuracy, retrieval hit@1 and hit@5, and retrieval p50 latency. `scripts/seed-demo.mjs` generates it with the same function as the README table, and a script test checks it.
- Fixed the missing keyboard focus outline on replay scenario links.
- Mobile decision: responsive web only, in [.plans/mobile-decision.md](.plans/mobile-decision.md). Walkthrough notes and script corrections are in [docs/video-notes.md](docs/video-notes.md). QA findings are in [docs/design/qa.md](docs/design/qa.md).

## v4 verification (measured 2026-12-11)

| Check | Result |
| --- | --- |
| Backend pytest through `backend/.venv` | 579 passed, 1 skipped |
| Backend offline evaluation | All gates passed. Guardrail precision and recall 1.000 on 32 red-team cases, 0 false positives. Query analysis and cache safety accuracy 1.000 |
| Frontend ESLint, TypeScript and Vite build | Passed |
| Frontend Vitest with Chrome and axe-core | 41 passed in 6 files |
| Node script tests | 9 passed, including README table and replay results parity |
| Playwright with Chrome and axe-core | 202 checks: data parity with run1.json, zero overflow and zero violations at 1440, 375 and 320 px in both themes, keyboard, reduced motion, forced colors and 200% zoom |
| `./verify --fast` | Docs, hygiene, frontend install, lint and tests passed. Backend steps need `uv`, which is not on PATH here, so pytest ran through the venv. Ruff ran through `backend/.venv/Scripts/ruff.exe` |

## v3 design

- Filing-desk treatment: warm paper and deep navy tokens with teal and blue accents, serif type only for filing excerpts, and a system theme default with a manual light and dark toggle.
- The replay is a three-column desk at desktop width. The replay library holds the selected case, the center card holds the question and the recorded answer with its citations, and the evidence panel holds the exact source passage, its filing location and the source chunk id.
- At mobile width the library becomes a two-column case grid above a single answer pane, and a citation opens a full-height passage sheet with a back control. Escape and back return focus to the citation that opened it.
- Missing evidence and grounding failure cases show typed notices with a next action instead of an answer. Live chat, evidence panel, landing and sign-in pages use the same tokens and type scale. Pulses and transitions respect reduced motion.
- README captures were retaken from the redesigned replay: 1440 x 900 dark desktop with the passage open, and 375 x 900 light mobile passage sheet.

## v3 verification (measured)

| Check | Result |
| --- | --- |
| `./verify --fast` | Passed: backend 579 passed and 1 skipped, frontend 39 passed in 6 files, lint, format, docs and hygiene |
| Playwright with Chrome and axe-core | Landing, sign-in, replay idle, all four replay cases, and both passage views at 1440 and 375 px in light and dark themes. Zero horizontal overflow and zero WCAG A/AA or best-practice violations once the landing word fade-in settles |
| Keyboard | Citations open the passage, Escape closes it, and focus returns to the opening citation at both widths |

## v2 polish

- The landing page opens the recorded demo directly and offers the same light and dark theme choice as the replay. Highlighted source labels and interactive focus indicators are easier to read.
- Chat and replay use side-by-side evidence at the desktop breakpoint. At mobile width, chat opens a bottom sheet and replay stacks its evidence below the answer.
- Evidence shortcuts work while focus is inside the panel. Brackets step between citations and Escape returns focus to the opening citation. Replay keeps focus on its button during playback and announces progress. Chat distinguishes loading, empty, and failed history.
- Added Vitest markup checks and Chrome DOM tests for the saved scenarios, themes, layouts, keyboard behavior, and chat states. Chrome uses a local mock API for authenticated chat.
- Hardened replay seeding and launcher failure handling. The results script validates its inputs and has a README table parity test. Added backend edge cases for citation order, exact quotes, refusal handling, and query filters. Fixed fiscal prefixes on both endpoints of a year range.
- README uses real local Chrome captures of the Apple margin replay. The measured PNG dimensions are 1280 x 900 for the dark desktop capture and 375 x 1802 for the light mobile capture.

## Local verification (measured)

| Check | Result |
| --- | --- |
| Frontend Vitest | 39 passed in 6 files, including 19 Chrome cases |
| Frontend ESLint, TypeScript and Vite production build | Passed |
| Chrome layout and axe-core 4.10.3 | Zero horizontal overflow and zero WCAG A/AA rule violations in the audited landing, chat with evidence, and replay with evidence states at both 375 px and 1280 px in both themes |
| Node launcher and report tests | 8 passed, including byte-for-byte replay fixture and README table parity |
| Backend pytest | 579 passed, 1 existing live integration skip |
| Backend Ruff | Formatting passed for 156 files. Lint passed |
| Backend offline evaluation | All gates passed. Guardrail precision, recall and F1 were 1.000 with 0 false positives. Query analysis and cache safety accuracy were 1.000 |
| Repository guards | Docs, hygiene, diff and commit checks passed. Diff used command-local Windows file-mode handling as described below |

## Skipped or run through a fallback

- Git Bash ran the fast wrapper at baseline. Its docs and hygiene steps passed, and the remaining steps stopped at missing uv or pnpm commands. The full wrapper and locked dependency installs were skipped locally. Frontend checks used the existing installed packages directly.
- The backend venv launcher points to a missing Python executable. Pytest and offline evaluations ran through a repository-local CPython 3.12.10 with the existing venv packages. Ruff ran through the existing standalone executable.
- The Windows worktree already reported a 100755 to 100644 mode change for the verify wrapper. Its tracked content and mode were preserved. The local diff guard ran with Git's file-mode comparison disabled for that command only.
- Live Supabase, retrieval, paid evaluations, hosted deployment, and manual screen-reader testing were outside the local verification run.

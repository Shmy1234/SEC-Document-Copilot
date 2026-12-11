# PROGRESS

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

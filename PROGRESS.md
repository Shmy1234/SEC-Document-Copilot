# PROGRESS

## Current goal
Finish and polish on the current `agent/v1-finish` branch; use COMMIT_PLAN.txt instead of commits.

## Done (measured this session)
- Added `/demo`: credential-free replay of four saved evaluation turns with selectable source excerpts, supported answers, refusal, and grounding failure.
- `node scripts/demo.mjs` deterministically seeds recordings and opens Vite; it selects the next free port. Launch measured at http://127.0.0.1:5176/demo.
- Added shareable scenario URLs, initial/playback/result states, focus return from evidence, responsive layout rules, and theme switching.
- Made dark mode the default, preserved explicit system/light choices, and respected reduced motion when scrolling to quotes.
- Linked the landing page to the replay; rewrote README for reviewers and preserved live setup/deployment in docs/guides/live-setup.md.
- `node scripts/results.mjs` reproduces README's historical results from checked-in JSON. No new live performance/accuracy claims.
- Frontend: `pnpm lint`, `pnpm test --run` (14 passed), `pnpm build` all passed.
- Backend via existing backend/.venv/Scripts/python.exe: ruff format (156 files), ruff check, pytest (570 passed, 1 existing skip) passed.
- Offline evaluations passed via `python -X utf8 -m evals.offline --markdown`: guardrails, query analysis, cache safety gates green.
- Documentation and hygiene guards passed using the existing virtual-environment Python.
- Script syntax, deterministic seed checks, README/report equality, local documentation links, and `git diff --check` passed.
- Server-render checks passed for initial, playback, both supported answers, missing evidence, and grounding failure. HTTP requests to demo routes/modules returned 200.

## UI revamp (this session, verified in the browser pane against a local mock API)
- Teal brand accent with semantic success/warning/info tokens; measured contrast: text tokens at least 4.5:1 in dark and light after darkening the light warning color.
- Router-path badge on answers, streaming progress card with elapsed time, citation chips with numbered badges, evidence panel with citation stepping (`[`/`]`), verbatim quote check, facts grid, EDGAR button, richer empty state.
- Checked at 375 px and 1024 px in light and dark; no horizontal overflow on landing or chat. The replay demo was checked in dark and light.
- Not verified: axe/Playwright audit (not a dependency), the 1280 px side-panel layout visually (pane is 1024 px), live streaming against the real backend.

## Unverified / known limitations
- Baseline `./verify --fast` could not execute in PowerShell. `bash ./verify --fast` failed because uv/Python were absent from PATH and pnpm install needed a TTY. Frontend lint/tests passed in that baseline.
- Existing virtual-environment Python later ran the component checks above. Dependency sync and the complete fast/full wrapper remain unverified; no tools were installed.
- Offline eval's initial run hit Windows console encoding; the UTF-8 retry passed. Pytest emitted an existing cache-write permission warning.
- The existing integration module is skipped unless RUN_RETRIEVAL_INTEGRATION=1. Live auth, DB, retrieval, paid evals, and hosted deployment were not exercised.
- Visual/responsive browser checks and automated axe auditing remain unverified: browser access host unavailable; automatic approval rejected native Microsoft Edge access because Computer Use was not approved for that app.
- Replay is preset recorded output, not live research; it includes saved excerpts rather than full neighboring passages or original filing links.
- docs/spec.md is absent; existing architecture/client brief and context documents supplied the workflow.

## Next
1. Run axe on the chat and demo routes; check the 1280 px side panel and keyboard paths.
2. Run `bash ./verify --full` with uv and Python on PATH, then verify live services with configured credentials and corpus.
3. Review and push `agent/v1-finish` with the push script.

## Existing changes preserved
- `verify` already had a 100755 -> 100644 mode change at session start; its contents were not changed. The first COMMIT_PLAN.txt line records this for owner review.
- COMMIT_PLAN.txt is locally ignored by .git/info/exclude; that read-only configuration was preserved.
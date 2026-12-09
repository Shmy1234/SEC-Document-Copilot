# PROGRESS (rewrite each session; newest state only; under 60 lines)

## Current goal
Factory setup on the existing repo (branch `human/factory-setup`), then the frontend UI/UX revamp.

## Done (verified)
- Working app: FastAPI/LangGraph backend, React SPA, evals (see README).
- `./verify --full` green locally (Windows, 569 backend tests, offline evals, frontend tests and build).
- Factory layer added: `./verify`, guard, protected paths, skills, engineering docs, verify CI.

## In progress
Nothing.

## Next (max 5, ordered)
1. Owner merges the factory-setup PR.
2. UI/UX revamp (frontend only) on `human/ui-revamp`: critique, direction approval, tokens, landing, chat, evidence panel, sign-in, states, responsive, axe in verify.

## Decisions made
- CI is one `verify` workflow (replaces `ci.yml`); `verify` wraps uv ruff/pytest/offline evals and pnpm lint/test/build.
- Dependency manifests and lockfiles are protected: new dependencies need the `protected-change` label.

## Gotchas / do not
- pnpm only; frontend is Vite, not Next.js. Local tools: `uv`, `pnpm` 10, Node 22.
- Backend pins Python 3.12 in `backend/.python-version`; on Windows put the uv and pnpm install folders on PATH before running `./verify`.
- Old comments stay; do not add comments in new or changed code.

## How to verify
`./verify --fast` (before commits), `./verify --full` (before a PR).

## Open questions for human
None.

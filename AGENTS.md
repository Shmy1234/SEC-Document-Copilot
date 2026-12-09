# Agent Instructions

This file is the source of truth for any coding agent (Claude Code, Cursor, Codex, etc.) working in this repo. Read it before touching code.

## Start of every session

1. Read `PROGRESS.md` and run `git log -10 --oneline`.
2. Run `./verify --fast`. If it is red before you change anything, stop and report.
3. Work only on the task or issue you were given. One task per session.

## Commands

- `./verify --fast`: backend ruff format/lint + tests, frontend lint + tests, docs and hygiene checks (run before every commit).
- `./verify --full`: fast plus offline evals, frontend build, guard against `main`, evidence in `artifacts/verify/` (run before a PR).
- Backend uses `uv` (`cd backend && uv run ...`); frontend uses `pnpm` only, never npm or yarn. The frontend is a Vite SPA, not Next.js.

## Stack

- **Backend:** Python + FastAPI
- **Frontend:** Vite + React SPA + TypeScript
- **Database:** Supabase Postgres (users, chats, source documents, chunks)
- **Migrations:** SQLAlchemy models + Alembic from the backend
- **Retrieval:** Supabase `pgvector` + Postgres full-text search
- **Auth:** Supabase Auth
- **Hosting:** Railway (backend service + frontend service)
- **LLM + embeddings:** OpenAI
- **LLM orchestration:** LangChain + LangGraph, LangSmith for tracing (replaced PydanticAI)

Stack is locked unless explicitly changed. Don't propose alternatives without a stated reason.

## Repo layout

```text
document-copilot/
├── AGENTS.md           # this file
├── README.md
├── data/               # local corpus + download script (payloads gitignored)
├── docs/               # specs, briefs, design notes, engineering standards
├── scripts/            # guard and protected paths (protected)
├── verify              # single entry point for all checks
├── PROGRESS.md         # current state, rewritten each session
├── backend/            # FastAPI service (see backend/AGENTS.md)
└── frontend/           # React SPA (see frontend/AGENTS.md)
```

## Dependency policy

**Default: write it yourself. Reach for a library only when the alternative would be non-trivial, error-prone, or reinvention of a standard.** Every dependency is a liability — bundle size, supply-chain risk, future upgrade work.

OK to depend on:

- Things that are genuinely hard to get right (HTTP clients, ASGI servers, SQL drivers, parsers, LLM SDKs, ORM, migrations, auth SDKs).
- The declared stack (FastAPI, React, Vite, Supabase clients, OpenAI SDK, LangChain/LangGraph/LangSmith, etc.).

Not OK:

- Helper libraries that wrap 5–20 lines of stdlib or platform APIs.
- Frameworks where a function would do.
- "Nicer API" layers on top of an already-present dependency.

Before adding a runtime dep, answer in the commit message:

1. What exactly does it do that we can't write in <30 lines of clear code?
2. How often does it get used?
3. What's its maintenance / transitive-dep footprint?

Per-stack specifics live in `backend/AGENTS.md` and `frontend/AGENTS.md`.

## Configuration

A single settings module is the source of truth for environment per service (`backend/app/config.py`, `frontend/lib/env.ts`). Do not call `os.getenv` / read `process.env` directly in app code. Do not call `load_dotenv` anywhere. If a third-party SDK reads env vars directly, mirror them in the settings module — don't sprinkle `setdefault` elsewhere.

Fail fast on startup if required config is missing. No silent fallbacks that hide real config errors.

## Code style (universal)

- **Small, obvious functions.** A 15-line function with clear names beats a three-class abstraction.
- **No premature abstraction.** Three similar lines is better than a badly-named base class. Extract when there's a third caller, not a hypothetical one.
- **No error handling for cases that can't happen.** Trust internal callers and framework guarantees. Validate only at boundaries: HTTP input, external APIs, DB writes, untrusted parsing.
- **No backwards-compat shims** unless explicitly asked for.
- **No feature flags** added speculatively.
- **Comments:** existing comments may stay. Do not add comments or docstrings in new or changed code; names, types and small functions carry intent, rationale goes in `docs/`. `./verify` checks added lines.
- **Keep files focused.** Prefer small modules.

## Factory rules

- Follow `docs/engineering/index.md`: SOLID, one-way dependencies, size limits, language standards.
- No AI attribution (no Co-Authored-By trailers, no "Generated with" lines) and no invisible Unicode in files, commits or PR text (`./verify` checks both).
- Never commit secrets or `.env`; configuration only as described above.
- Write the failing test first (`tdd` skill). Smallest diff that passes. Refactors are separate tasks.
- Never edit paths listed in `scripts/protected-paths.txt` (CI, dependency manifests and lockfiles, eval thresholds, tool configs, this file) without the `protected-change` approval on the PR. If one looks wrong, stop and say why.
- Do not mass-reformat or mass-strip existing code. Touch only the files the task needs.
- Never claim a result you did not measure. Label results as simulated, estimated or measured.
- Ask before anything public, destructive or irreversible. Never merge, release or push to `main`.
- Before ending: rewrite `PROGRESS.md`, commit on the task branch, put the verify summary in the PR body.

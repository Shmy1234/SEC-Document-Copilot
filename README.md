# SEC Document Copilot

Ask a question about a company filing. Get an answer with the passage that supports it, or a clear refusal when the evidence is missing.

[![Verify](https://github.com/Shmy1234/SEC-Document-Copilot/actions/workflows/verify.yml/badge.svg)](https://github.com/Shmy1234/SEC-Document-Copilot/actions/workflows/verify.yml)

Analysts need to defend an answer, not just find one. This project connects a streamed research answer to its SEC filing evidence and checks quotes and numbers before accepting the response.

## Try it in a minute

With Node.js 22+ installed, run from the repository root. The launcher uses pnpm if it needs to install frontend dependencies.

```sh
node scripts/demo.mjs
```

This seeds four scenarios from a checked-in evaluation recording, installs frontend dependencies if needed, and asks Vite to open **http://127.0.0.1:5173/demo** (or the next available port). Stop with Ctrl+C. The command requires network access only if dependencies need installing.

1. Choose **Financial lookup** and click **Replay answer**. **Pause**, **Step** and **Reset** control the simulated playback. The result shows the router path the recorded turn took.
2. Select **Show passage** to inspect the exact recorded citation.
3. Try **Missing evidence** and **Grounding failure** to see how the system declines unsupported answers.
4. Below the replay, **Measured results** shows the evaluation numbers from the table under [Results you can reproduce](#results-you-can-reproduce), generated from the same reports.

The demo needs no account, database, or API keys. Answers and excerpts are recorded outputs from `backend/evals/results/answer_runs/run1.json`; playback timing is simulated. It supports preset scenarios, rather than arbitrary questions. Share a scenario using its URL, such as `/demo?case=risk`.

![Recorded Apple gross margin answer with the selected filing passage beside it in the dark desktop layout](docs/images/replay-desktop-dark.png)

[View the same replay and passage in the light mobile layout](docs/images/replay-mobile-light.png).

## What the live app does

- Searches the Apple, Microsoft, NVIDIA, Alphabet, and Amazon filing corpus with vector and full-text retrieval, then reranks passages.
- Routes focused questions to a quick search and broader research to a bounded LangGraph tool loop, with optional approval of research plans. Each answer carries a badge naming the path it took (Instant, Direct, Quick search, Deep research), and a live progress card shows the stage and elapsed time while it runs.
- Streams answers with citation chips. Selecting a citation opens its quote highlighted in context, nearby passages, filing metadata, a check that the quote appears verbatim in the passage, and an EDGAR link; `[` and `]` step between citations while focus is in the evidence panel. Escape closes it and returns focus to the opening citation.
- Checks cited quotes against retrieved evidence and checks numerical claims. Grounding failures withhold the answer through a typed error.
- Uses Supabase email auth, user-owned chat history, row-level security, and backend authorization checks.

For live questions, follow the [configuration, ingestion, and deployment guide](docs/guides/live-setup.md). Live operation requires Supabase, OpenAI credentials, migrations, and an ingested corpus. The recorded demo does not validate those services.

## Architecture

```mermaid
flowchart LR
    Analyst --> UI[React + Vite SPA]
    UI --> Auth[Supabase Auth]
    UI --> API[FastAPI + LangGraph]
    API --> Search[Hybrid retrieval + reranking]
    Search --> DB[(Supabase Postgres / pgvector / full-text)]
    API --> Models[OpenAI models]
    Models --> Grounding[Quote and number validation]
    Grounding --> Stream[Answer + citations / typed refusal]
    Stream --> UI
    SEC[SEC filings] --> Ingest[Docling / chunk / embed]
    Ingest --> DB
    Recording[Checked-in evaluation recording] --> Replay[Credential-free demo]
```

The backend owns retrieval, generation, validation, and persistence. Browser code holds only browser-safe auth configuration. See the [architecture and contracts](docs/architecture.md).

## Results you can reproduce

These are **historical measured** evaluation snapshots, not fresh measurements from this polish run. Generate this table directly from the checked-in reports:

```sh
node scripts/results.mjs
```

| Result | Historical measured value | Evidence |
| --- | --- | --- |
| Answer accuracy, LLM judged | 67.7% mean (65%, 69%, 69%); 100 questions/run | answer_runs/run1-3.json |
| Retrieval hit@1 | 40.5% baseline / 60.8% reranked; 74 queries | retrieval.json |
| Retrieval hit@5 | 55.4% baseline / 73.0% reranked | retrieval.json |
| Retrieval latency, p50 | 751 ms baseline / 1851 ms reranked | retrieval.json |

Source reports: [answer runs](backend/evals/results/answer_runs) and [retrieval results](backend/evals/results/retrieval.json). Reranking improves retrieval accuracy in this snapshot and adds latency. Answer accuracy uses an LLM judge against reference answers; blocked turns and refusals count as misses on answerable questions. This is a small, curated benchmark, not a production reliability estimate.

To run new evaluations with configured services, use `uv run python -m evals.retrieval_eval` and `uv run python -m evals.run_eval` from `backend/`. Use `--help` for evaluation options; the retrieval golden set predates the section-label backfill, so older target chunk IDs can undercount retrieval quality.

## Where to review the engineering

| Concern | Start here |
| --- | --- |
| Grounding contract and citation validation | [validator.py](backend/app/grounding/validator.py) |
| Research graph and answer routing | [graph.py](backend/app/chat/graph.py), [routing.py](backend/app/chat/routing.py) |
| Bounded research tool loop | [agent.py](backend/app/assistant/agent.py) |
| Hybrid retrieval and rank fusion | [retriever.py](backend/app/retrieval/retriever.py), [fusion.py](backend/app/retrieval/fusion.py) |
| Offline regression evaluations | [offline.py](backend/evals/offline.py) |
| Source inspection and quote highlighting | [EvidencePanel.tsx](frontend/src/components/chat/EvidencePanel.tsx) |

Stack: Python / FastAPI, LangChain / LangGraph, OpenAI, Supabase Postgres / pgvector / Auth, React / TypeScript / Vite, Tailwind, and shadcn/ui. Deployment targets Railway frontend and backend services.

## Verification

```sh
bash ./verify --fast
bash ./verify --full
```

The fast check runs backend formatting, lint and unit tests, frontend lint and tests, and documentation/hygiene checks. Full adds offline evaluations, the frontend build, and branch/diff guards; evidence is written under ignored `artifacts/verify/`. Windows requires Git Bash, Python, uv, Node.js, and pnpm on PATH.

Frontend checks can also run independently:

```sh
pnpm --dir frontend lint
pnpm --dir frontend test --run
pnpm --dir frontend build
```

Run the launcher and results checks from the repository root.

```sh
node --test scripts/demo.test.mjs scripts/results.test.mjs
```

Vitest runs the browser cases when it finds Chrome or Chromium. Set `CHROME_PATH` to select a browser and `AXE_PATH` to a local axe-core script to include WCAG A and AA rule checks. The chat browser cases use a local mock API. Set `CAPTURE_REPLAY=1` to refresh the screenshots.

Regenerate the demo data and its measured results with `node scripts/seed-demo.mjs`. [PROGRESS.md](PROGRESS.md) records the checks actually run and outstanding verification.

## Limits

- Grounding checks establish consistency with retrieved passages; they cannot guarantee that retrieval found every relevant disclosure or that an answer interprets it correctly.
- The corpus is curated and static. It excludes companies and periods beyond the configured filings. This is a research aid, not investment advice.
- The replay exposes saved citation excerpts only. Surrounding chunks and original filing links require the live backend.
- Live evaluations spend API credits and depend on the configured corpus and model behavior. Historical results can change after model or data updates.
- Hosted deployment, live auth and retrieval, and manual assistive-technology testing need separate verification. No public demo deployment is claimed.
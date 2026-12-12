# SEC Document Copilot | Research answers with inspectable evidence

**A fluent filing answer is useless if an analyst cannot defend its claims.**
A speculative multi-path router combines hybrid retrieval and bounded research with verbatim quote and numerical grounding checks before an answer reaches the analyst.

**Python / FastAPI / LangGraph / Supabase pgvector / React / TypeScript** | **Historical evaluations + offline guardrail gates**

[Sahil Regonda](https://github.com/Shmy1234) | [Interactive tour](#60-second-interactive-demo) | [Live setup](docs/guides/live-setup.md)

[![Verify](https://github.com/Shmy1234/SEC-Document-Copilot/actions/workflows/verify.yml/badge.svg)](https://github.com/Shmy1234/SEC-Document-Copilot/actions/workflows/verify.yml)

![Recorded Apple gross margin answer with the selected filing passage in the source pane beside it, with the replay history on the left](docs/images/replay-desktop-dark.png)

## Headline Performance & Verification Metrics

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

| Additional evidence | Recorded result | Provenance / reproduce |
| --- | --- | --- |
| Retrieval latency, p95 | 1011 ms baseline / 2509 ms reranked | Measured; [retrieval.md](backend/evals/results/retrieval.md) |
| Red-team guardrails | 32 cases; precision and recall 1.000; 0 false positives | Measured offline, 2026-12-11; `cd backend` then `uv run python -m evals.offline --markdown` |
| Backend tests | 579 passed, 1 integration test skipped | Measured, 2026-12-11; `cd backend` then `uv run pytest -q -m "not integration"` |
| Cited but inaccurate answers | 7, 5, 5 across the three runs | Derived from measured answer reports; see [video notes](docs/video-notes.md) |

## Key Engineering Highlights & Tradeoffs

- **Speculate, then route.** Quick-path corpus retrieval starts before the router decides. Instant and Direct routes cancel unneeded work; Quick search consumes the evidence; Deep research runs a bounded tool loop and falls back to Quick search on failure or budget exhaustion. This overlaps routing and retrieval at the cost of speculative work.
- **Validate before accepting.** The grounding validator checks verbatim quotes and whether cited evidence supports claims and figures. Typed failures withhold the answer. This improves inspectability but does not turn grounding into a guarantee of answer correctness.
- **Spend latency deliberately.** Reranking improves Hit@1 from 40.5% to 60.8% while p50 rises from 751 to 1851 ms. Both sides of that tradeoff are reported above.
- Searches the Apple, Microsoft, NVIDIA, Alphabet, and Amazon filing corpus with vector and full-text retrieval, then reranks passages.
- **Visible execution.** Optional research-plan approval, path badges and streamed progress expose which route ran and how the answer was assembled.
- Streams answers with citation chips. Selecting a citation opens its quote highlighted in context, nearby passages, filing metadata, a check that the quote appears verbatim in the passage, and an EDGAR link; `[` and `]` step between citations while focus is in the evidence panel. Escape closes it and returns focus to the opening citation.
- Uses Supabase email auth, user-owned chat history, row-level security, and backend authorization checks.

For live questions, follow the [configuration, ingestion, and deployment guide](docs/guides/live-setup.md). Live operation requires Supabase, OpenAI credentials, migrations, and an ingested corpus. The recorded demo does not validate those services.

## System Architecture

```mermaid
flowchart LR
    Analyst --> UI[React + Vite SPA]
    UI --> Auth[Supabase Auth]
    UI --> API[FastAPI + LangGraph]
    API --> Router[Speculative multi-path router]
    Router --> Search[Hybrid retrieval + reranking]
    Router --> Research[Bounded research / Quick fallback]
    Research --> Search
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

### Module map

| Concern | Start here |
| --- | --- |
| Grounding contract and citation validation | [validator.py](backend/app/grounding/validator.py) |
| Research graph and answer routing | [graph.py](backend/app/chat/graph.py), [routing.py](backend/app/chat/routing.py) |
| Bounded research tool loop | [agent.py](backend/app/assistant/agent.py) |
| Hybrid retrieval and rank fusion | [retriever.py](backend/app/retrieval/retriever.py), [fusion.py](backend/app/retrieval/fusion.py) |
| Offline regression evaluations | [offline.py](backend/evals/offline.py) |
| Source inspection and quote highlighting | [EvidencePanel.tsx](frontend/src/components/chat/EvidencePanel.tsx) |

Stack: Python / FastAPI, LangChain / LangGraph, OpenAI, Supabase Postgres / pgvector / Auth, React / TypeScript / Vite, Tailwind, and shadcn/ui. Deployment targets Railway frontend and backend services.

## 60-Second Interactive Demo

With Node.js 22+ installed, run from the repository root. The launcher uses pnpm if it needs to install frontend dependencies.

```sh
node scripts/demo.mjs
```

This seeds four original evaluation recordings plus labeled scripted router scenarios, installs frontend dependencies if needed, and asks Vite to open **http://127.0.0.1:5173/demo** (or the next available port). Stop with Ctrl+C. The command requires network access only if dependencies need installing.

1. Try **Instant** and **Direct** for labeled scripted no-search paths, then **Deep research** for a scripted three-step, two-filing synthesis. These are simulations; they do not contribute evaluation metrics.
2. Choose **Financial lookup** and click **Replay answer**. **Pause**, **Step** and **Reset** control the simulated playback. The result shows the router path the recorded turn took.
3. Select **Show passage** to inspect the exact recorded citation.
4. Try **Missing evidence** and **Grounding failure** to see how the system declines unsupported answers.
5. Below the replay, **Measured results** shows the evaluation numbers from the table under [Results you can reproduce](#headline-performance--verification-metrics), generated from the same reports.

**Provenance:** all four original evaluated turns took Quick search. Instant, Direct and Deep research are scripted simulations; the 900 ms playback delay is simulated timing, not model latency.

The demo needs no account, database, or API keys. Answers and excerpts are recorded outputs from `backend/evals/results/answer_runs/run1.json`; playback timing is simulated. It supports preset scenarios, rather than arbitrary questions. Share a scenario using its URL, such as `/demo?case=risk`.

<img alt="Mobile replay showing the recorded answer" src="docs/images/replay-mobile-answer.png" width="300"> <img alt="Mobile source passage sheet opened from a citation" src="docs/images/replay-mobile-light.png" width="300">

## Verification & Reproducibility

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

## Scope & Limitations

- Grounding checks establish consistency with retrieved passages; they cannot guarantee that retrieval found every relevant disclosure or that an answer interprets it correctly.
- The corpus is curated and static. It excludes companies and periods beyond the configured filings. This is a research aid, not investment advice.
- The replay exposes saved citation excerpts only. Surrounding chunks and original filing links require the live backend.
- Live evaluations spend API credits and depend on the configured corpus and model behavior. Historical results can change after model or data updates.
- Hosted deployment, live auth and retrieval, and manual assistive-technology testing need separate verification. No public demo deployment is claimed.
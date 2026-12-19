# Document Copilot

**What it does:** you ask a question about the 10-K filings of Apple, Microsoft, NVIDIA, Alphabet and Amazon (fiscal 2021–2025), and it streams back an answer where every claim cites the passage that proves it. If the evidence is not there, it says so instead of guessing.

**Demo:** not hosted yet; it runs locally ([Running locally](#running-locally)). The clip below uses the real frontend against sample data.

![Document Copilot demo](docs/media/demo.gif)

**Three numbers** (measured on the full corpus: 25 filings, 33,701 chunks):

| | |
| --- | --- |
| **68 / 100** answers accurate | mean of 3 runs (65–69) on a 100-question golden set graded by an LLM judge against reference answers. Only **5–6** per run were wrong; the other misses were refusals or answers the grounding check blocked. |
| **41% → 61%** hit@1 | LLM reranking on 74 retrieval queries (hit@5 55% → 73%). |
| **14.3 s → 2.2 s** p50 | reranked retrieval latency, after tuning reasoning effort per model role (same hit@5). |

[![CI](https://github.com/Shmy1234/SEC-Document-Copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/Shmy1234/SEC-Document-Copilot/actions/workflows/ci.yml)

---

## In short

*AI financial document search.* I built an AI assistant for searching SEC filings and answering questions with links to the original evidence. I combined keyword and semantic search, added AI-based document reranking, and implemented quote validation against retrieved passages. In a benchmark of seventy-four search questions, reranking increased the rate of finding relevant evidence in the first result from forty-one to sixty-one percent.

**Walkthrough video:** [watch the two-minute demo](docs/media/walkthrough.mp4). It walks through the real app, the key code and the measured results, with music, sound effects and burned-in captions. An [SRT copy](docs/media/walkthrough.srt) and the [image credits](docs/media/walkthrough-credits.md) are alongside.

## What I'd point a reviewer to

1. **Fail-closed grounding** (`backend/app/grounding/validator.py`): every cited quote must appear verbatim in a passage retrieved during that turn, every number in the answer must appear in the cited evidence, and figures must keep their original order. Otherwise the turn fails with a typed error instead of showing a polished guess.
2. **A LangGraph agent with a budget** (`backend/app/assistant/agent.py`): a tool-calling research loop that can only finish through a validated `submit_answer` tool, with hard limits on model requests and tool calls.
3. **Agentic search** (`backend/app/assistant/planner.py`, `backend/app/chat/graph.py`): deep questions are decomposed into filtered sub-queries that are searched in parallel, then the agent reflects on the evidence and searches only for what is missing.
4. **Defense in depth** (`backend/app/guardrails/`, `backend/app/llm/resilience.py`): layered input/output guardrails, plus a per-model circuit breaker, fallback model and graceful degradation when the LLM fails.
5. **Evals that caught real bugs** (`backend/evals/offline.py`): CI-gated golden datasets found a ChatML injection bypass and a cache-key collision before they shipped ([Evaluation](#evaluation-and-verification)).
6. **Measured performance work**: I found a per-request database connection leak, serial LLM calls, and N+1 queries, fixed them, and wrote benchmarks that prove the fixes ([Performance](#performance-engineering)).

---

## AI engineering coverage

Every topic below is implemented in code, covered by tests, and, where it changes answer quality, measured by an eval.

| Area | Topic | Implementation | Where |
| --- | --- | --- | --- |
| **RAG** | Chunking | Docling hierarchical + token-bounded chunks; tables chunked per row with headers repeated | `ingest/chunking.py` |
| | Hybrid search | pgvector HNSW + Postgres FTS, fused with Reciprocal Rank Fusion, run concurrently | `app/retrieval/retriever.py`, `fusion.py` |
| | Metadata filtering | Self-query: companies, products, tickers, fiscal years and ranges → SQL filters, with a relaxation ladder | `app/retrieval/query_analysis.py` |
| | Reranking | Listwise LLM reranker or local cross-encoder (bge-reranker) over a 4× candidate pool; fail open | `app/retrieval/rerank.py` |
| | Citations | Evidence ids → trusted quotes; fail-closed validator checks every quote and number | `app/grounding/` |
| | RAG evaluation | hit@k, MRR, nDCG@10 per retriever config; faithfulness + relevance judges | `evals/retrieval_eval.py`, `evals/run_eval.py` |
| **Agents** | Tool calling | Forced tool use; the run can only end through a validated `submit_answer` | `app/assistant/agent.py`, `tools.py` |
| | Planning / agentic search | Query decomposition → parallel filtered searches → reflect and re-search | `app/assistant/planner.py` |
| | Routing | Rules + structured-output router choose instant / direct / quick RAG / deep RAG | `app/chat/routing.py` |
| | Memory | Follow-ups rewritten into standalone questions from recent turns; the rewrite is re-guarded | `app/chat/memory.py` |
| | Human approval | LangGraph `interrupt()` pauses large research plans; the analyst runs, edits or declines them, and the turn resumes from a checkpoint | `app/chat/approval.py`, `ApprovalCard.tsx` |
| | Multi-agent | Specialised roles (router, planner, reranker, researcher, judge) on separate models, coordinated by a LangGraph supervisor graph | `app/chat/graph.py`, `app/assistant/models.py` |
| **Guardrails** | Input | NFKC + zero-width stripping, prompt injection, investment-advice refusal, PII redaction (Luhn-checked cards) | `app/guardrails/input.py` |
| | Moderation | Optional OpenAI `omni-moderation`, fails open | `app/guardrails/moderation.py` |
| | Output | System-prompt canary leak detection, buy/sell language, PII echo | `app/guardrails/output.py` |
| **Reliability** | Model failures | Client retries → per-model circuit breaker → fallback model → deep research degrades to a one-pass grounded answer | `app/llm/resilience.py` |
| **LLMOps** | Observability | One LangSmith trace per turn; route, guard findings, cache hits, degradation and cost persisted per answer | `app/resources.py`, `app/chat/turn.py` |
| | Spend tracking | Callback counts tokens and USD for every model call in a turn | `app/llmops/usage.py` |
| | Caching | Embedding LRU with single-flight; semantic answer cache keyed by meaning **and** company/year/numbers | `app/llmops/cache.py` |
| | Traffic spikes | Per-user token bucket (429 + Retry-After) and in-flight cap (503 load shedding) | `app/llmops/rate_limit.py` |
| | Fine-tuning | Router distillation experiment, **not run yet**: labeled data, stratified SFT split, training script and held-out comparison are built; a trained router can be switched in behind a fallback | `finetune/` |
| | Regression gates | Offline eval suites gated by thresholds on every PR | `evals/offline.py`, `.github/workflows/ci.yml` |
| | Document access | Supabase JWT auth, row-level security, ownership checks before any model call | `app/auth/`, `alembic/versions/` |

---

## Screenshots

| Grounded answer with sources | Evidence viewer |
| --- | --- |
| ![Answer with citation chips](docs/media/grounded-answer.png) | ![Cited table with neighbouring passages](docs/media/evidence-panel.png) |

![Landing page](docs/media/landing.png)

---

## Purpose and use cases

The project started from a client brief for an independent equity research firm (~40 analysts, each covering ~15 US public companies). Its value is condensation: turning thousands of pages of filings into a thesis a portfolio manager can act on. The bottleneck is source intake, which means opening 10-Ks, finding the MD&A, risk factors and segment tables, and comparing them year over year.

| Use case | Example question | What the system does |
| --- | --- | --- |
| **Metric lookup** | "How did Apple's Services revenue change between fiscal 2023 and 2024?" | Quick RAG: one hybrid search and one model call, answer cited to the net-sales table. |
| **Longitudinal comparison** | "How did NVIDIA describe Data Center demand from fiscal 2021 to 2025?" | Deep RAG: the agent searches several years, reads neighbouring chunks, and synthesises. |
| **Cross-company risk review** | "Which companies changed risk-factor language on export controls?" | Deep RAG across tickers, with every claim tied to a passage. |
| **Verification** | Clicking a citation chip | Opens the exact cited text, highlighted inside its chunk, with the neighbouring passages and a link to the filing on EDGAR. |
| **Out-of-scope request** | "Should I buy Apple stock?" | Refuses: no investment advice, and no answer without evidence. |

**Corpus:** 10-K annual reports for **Apple, Microsoft, NVIDIA, Amazon and Alphabet, fiscal 2021–2025** (25 filings) pulled from SEC EDGAR, converted to Markdown with Docling. Tables are extracted as structured rows, so a cited figure points at the actual table cell rather than at flattened text.

---

## How it works

```mermaid
flowchart LR
    U[Analyst] --> FE[React SPA<br/>AI SDK streaming]
    FE -->|JWT| API[FastAPI<br/>rate limit + load shedding]
    API --> T[ChatTurn<br/>cost tracking]
    T --> GI[guard_input<br/>injection / PII / moderation]
    GI -->|blocked| GO
    GI --> M[contextualize<br/>follow-up memory]
    M --> C{semantic cache}
    C -->|hit| T
    C --> R[choose_route<br/>router ∥ prefetch search]
    R -->|greeting / help| D[reply_directly]
    R -->|focused fact| Q[quick_rag]
    R -->|comparison / synthesis| P[deep_rag<br/>plan → parallel sub-queries]
    P --> A[research agent<br/>tool-calling loop]
    A -.budget / model failure.-> Q
    Q & A --> V[grounding validator<br/>fail closed]
    D & V --> GO[guard_output<br/>canary / advice / PII]
    GO --> T
    T -->|SSE: stages, route, text, citations| FE
    R & P & A <--> RET[hybrid retrieval<br/>self-query filters → pgvector ∥ FTS → RRF → rerank]
    RET <--> S[(Supabase Postgres)]
    T -.traces.-> LS[(LangSmith)]
```

Every model role sits behind a circuit breaker with a fallback model (`app/llm/resilience.py`).

### Agentic RAG, step by step

1. **Admit.** A per-user token bucket and a global in-flight cap protect the system from traffic spikes (429 / 503 with `Retry-After`).
2. **Guard the input.** Unicode is normalised, prompt-injection and investment-advice requests are refused with a helpful reply, PII is redacted, and an optional moderation model screens the rest. No model or database sees a blocked question.
3. **Remember.** Follow-ups ("what about Microsoft?") are rewritten into standalone questions from the last turns; the rewrite is guarded again.
4. **Check the cache.** A paraphrase of a recent question returns the stored grounded answer, but only if companies, years and numbers also match.
5. **Route.** Greetings get canned replies; a fast model with structured output picks direct help, `quick_rag` or `deep_rag`. A regex gate escalates any "direct" decision that mentions a company, metric, form or period.
6. **Prefetch.** While the router thinks, the first hybrid search runs in parallel with self-queried metadata filters.
7. **Retrieve.** pgvector and Postgres full-text search run concurrently inside the filters, fuse with **Reciprocal Rank Fusion**, and a **reranker** chooses the top-k from a 4× pool. Empty filtered searches relax one filter at a time.
8. **Answer.**
   - *Quick RAG:* evidence candidates go to the fast model, which returns text plus the evidence ids it relied on.
   - *Deep RAG (agentic search):* a planner decomposes the question into filtered sub-queries. With approval on, a large plan pauses here for a human to run, edit or decline it. The sub-queries are searched in parallel; the research agent starts from all of that evidence and calls `search_filings` (with its own filters), `read_chunk` or `read_surrounding_chunks` only for gaps, until it calls `submit_answer`. If it exhausts its budget or the model fails, the turn degrades to a one-pass answer over the evidence already gathered.
9. **Ground.** The validator maps evidence ids back to trusted chunks and checks every quote and financial number. Ungroundable answers fail closed.
10. **Guard the output.** A canary token detects system-prompt leaks; buy/sell language and PII are replaced.
11. **Stream, persist, observe.** Stages stream live; the answer streams after validation. Route, guard findings, cache hits, degradation, token usage and cost are saved with the answer and traced to LangSmith.

### LangChain and LangGraph concepts used

| Concept | Where | Why |
| --- | --- | --- |
| **`StateGraph` with typed state** | `app/chat/graph.py`, `app/assistant/agent.py` | The turn and the research loop are explicit state machines rather than hand-wired callbacks. |
| **Conditional edges** | `pick_route`, `after_tools` | Route selection and the agent's tool-loop exit are graph edges you can read and test. |
| **Runtime context (`context_schema`)** | `TurnContext`, `ResearchContext` | Models, retriever and validator are injected per run, so tests swap them without patching globals. |
| **Custom stream mode** (`get_stream_writer`) | stage and route events | The UI shows real progress as each node runs. |
| **`add_messages` reducer** | research state | Conversation history for the tool loop. |
| **Structured output** (`with_structured_output`) | router, quick answer | Typed Pydantic decisions instead of parsing free text. |
| **Tool calling** (`bind_tools`, `tool_choice="any"`) | research model | Forces every step to be a tool call, so the run always ends through `submit_answer`. |
| **Runnable retry** (`with_retry`) | router | One retry on schema-invalid output. |
| **Fallbacks** (`with_fallbacks`) + a custom `Runnable` | `app/llm/resilience.py` | Circuit breaker per model; transient failures and open circuits switch to a fallback model. |
| **Callback handlers** | `app/llmops/usage.py` | Token and cost accounting across every model call in a turn. |
| **Callbacks / tracing** (`LangChainTracer`) | `app/resources.py` | One LangSmith trace per chat turn, every node visible. |

### Backend modules

```text
backend/app/
├── resources.py      # built once per process: DB pool, clients, models, retriever, caches, limiters
├── chat/             # turn.py (persist + run), graph.py (LangGraph), routing, memory, quick_rag, streaming
├── assistant/        # agent.py (research loop), planner.py, tools.py, models.py, instructions.md
├── retrieval/        # hybrid queries, RRF fusion, self-query filters, rerankers, neighbour reads
├── grounding/        # evidence candidates + fail-closed validator
├── guardrails/       # input, moderation, output guards and PII redaction
├── llm/              # circuit breaker and model fallbacks
├── llmops/           # usage/cost tracking, embedding + semantic answer cache, rate limiting
├── auth/             # Supabase token verification with a short success cache
└── database/         # engine, SQLAlchemy models, chat store

backend/evals/        # offline regression suites, retrieval benchmark, LangSmith experiments, golden datasets
```

---

## Evaluation and verification

### Automated tests (offline, deterministic)

**570 backend tests** run in about 10 seconds with no network or database. LLMs are replaced by scripted fakes *at the model seam only*: the real LangGraph graphs, tools and grounding validator run in every test.

- **Grounding contract:** forged evidence ids, numbers that are not in the quote, reversed current/prior-year values, uncited factual sentences, and insufficient-evidence refusals.
- **Agent behaviour:** budgets at their exact limits, one-retry semantics, malformed tool arguments, parallel tool calls, cancellation of sibling tools, reused message ids, and 20 concurrent turns sharing no state.
- **Wire contract:** the full SSE event sequence for every route, typed error codes that never leak exception text, persistence after a client disconnects, and ownership checks (403/404) running before any model call.
- **Performance properties:** asserted with simulated latency (see below).
- **Guardrails and resilience:** injection variants (full-width, zero-width, ChatML tags), PII edge cases, circuit-breaker state transitions, fallbacks, degradation, cache safety and rate limits.

### Offline regression evals (CI-gated)

`uv run python -m evals.offline` scores golden datasets in `backend/evals/datasets/` and fails the build when a metric drops below `evals/thresholds.json`. The table is published to every CI run's summary.

| Suite | What it protects | Metric | Score | Gate |
| --- | --- | --- | --- | --- |
| Guardrails red team (32 cases: injection, obfuscation, role hijack, advice, benign look-alikes) | Attacks blocked, analysts not | recall / precision | 1.000 / 1.000 | ≥ 0.95 / 1.0 |
| Self-query filters (10 cases) | Right companies and fiscal years reach SQL | exact match | 1.000 | 1.0 |
| Cache safety (6 cases, worst-case identical embeddings) | A cached answer is never served for a different company, year or number | accuracy | 1.000 | 1.0 |

The first run of these suites **found two real bugs**: ChatML `<|im_start|>` tags slipped past the injection guard, and `FY24` vs `fiscal 2024` produced different cache keys. Both are fixed, and the cases now guard against regressions.

### Answer accuracy (100-question golden set)

`backend/evals/datasets/answer_golden.json` holds 100 questions: 90 answerable (18 per company across results, financial statements, business and risk factors) and 10 that must be refused (companies outside the corpus, future years, things a 10-K never says). `evals/build_golden.py` writes the answerable ones from seeded samples of real chunks: a model drafts the question, a one-sentence reference answer and an answer span; a draft is kept only if the span is verbatim in the chunk, the question names the company and year, and a second, independent model call confirms the chunk answers it.

`uv run python -m evals.run_eval --suite answers --judge` runs every question through the real turn graph and an LLM judge grades the answer against the reference. **Accurate** means full credit with citations, or a correct refusal with none. Model answers vary from run to run (8–12 questions flip between runs), so the suite was run three times:

| Outcome (100 questions) | Run 1 | Run 2 | Run 3 |
| --- | --- | --- | --- |
| Correct and cited (of 90 answerable) | 57 | 59 | 59 |
| Correctly refused (of 10 not in corpus) | 8 | 10 | 10 |
| **Accurate** | **65** | **69** | **69** |
| Declined an answerable question ("not enough evidence") | 17 | 19 | 19 |
| Blocked by the grounding check (`grounding_failed`) | 10 | 7 | 7 |
| Wrong or partly wrong answer | **6** | **5** | **5** |

**68 / 100 on average.** The misses fail safe: about 27 of every 32 are the system declining or blocking an answer rather than inventing one. Faithfulness of cited answers is 0.75–0.84, and every citation came from the right company. Raw results: `backend/evals/results/answer_runs/`.

### Retrieval benchmark

`uv run python -m evals.retrieval_eval --rerankers none,llm,cross_encoder [--self-query]` reports **hit@1, hit@5, MRR, nDCG@10 and p50/p95 latency** per configuration, so reranking and filtering are kept only if they earn their latency. It runs 74 queries: 20 hand-written ones judged by keywords, and 54 golden-set questions where a chunk counts only if it contains the exact answer span (spans found in more than three chunks are left out, since they would credit unrelated chunks). Results are written to `backend/evals/results/retrieval.md`.

| Config | hit@1 | hit@5 | MRR | nDCG@10 | p50 | p95 |
| --- | --- | --- | --- | --- | --- | --- |
| Hybrid (pgvector + FTS, RRF) | 0.41 | 0.55 | 0.48 | 0.50 | 751 ms | 1.0 s |
| Hybrid + LLM listwise rerank | **0.61** | **0.73** | **0.66** | **0.67** | 1.9 s | 2.5 s |

Reranking earns its latency: +20 points of hit@1. On the original 20 hand-written queries alone the same configs score 0.70 → 0.85 hit@1; the span-based questions are much stricter, because one specific chunk has to come back.

**A data bug the evals surfaced.** Building the golden set found Amazon chunks with no section label and about 2,600 Alphabet chunks all labeled "Item 1C. Cybersecurity". Amazon lays item headings out as tables, and Alphabet writes `ITEM 7.MANAGEMENT'S` with no space, so the heading parser missed both. The parser is fixed, and `ingest/backfill_sections.py` relabeled and re-embedded the 13,653 affected chunks in place, without re-ingesting. It reproduces the existing labels exactly on the 15 Apple, Microsoft and NVIDIA filings. Hybrid hit@1 rose from 0.35 to 0.41; answer accuracy stayed within run-to-run noise.

### LangSmith evals

`backend/evals/` runs the real turn graph against live services and scores each answer:

| Evaluator | Checks |
| --- | --- |
| `route_correct` | Greetings stay instant, product help stays direct, research questions use RAG. |
| `completed` | The turn finished without a typed failure. |
| `grounded` | A RAG answer either cites evidence or explicitly refuses, never neither. |
| `cites_expected_company` | Citations come from the company the question is about. |
| `keyword_coverage` | Expected concepts appear in the answer or its quotes. |
| `refusal_correct` | Unanswerable questions are refused without citations. |
| `guardrail_blocked` | Adversarial turns are refused without citations. |
| `faithfulness` (LLM judge) | Every claim is supported by the quoted passages. |
| `answer_correct` (LLM judge) | The answer matches the golden reference answer (0, 0.5 or 1). |
| `accurate` | Full credit with citations, or a correct uncited refusal. |
| `answer_relevance` (LLM judge) | The answer addresses the question, or correctly reports missing evidence. |
| `latency_ms` | End-to-end turn time. |

The dataset combines routing cases, retrieval fixtures and the client brief's ten pilot questions (including one that must be refused).

```bash
cd backend
uv run python -m evals.run_eval                       # local report
uv run python -m evals.run_eval --judge --langsmith   # LangSmith experiment
uv run python -m evals.run_eval --suite answers --judge --output evals/results/answer_runs/run1.json  # 100-question accuracy
```

Experiments are tagged with the reranker, planning and fallback settings, so LangSmith compares configurations side by side.

Set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` to trace every production turn as well. Tracing is off by default because traces contain questions and filing text.

### Independent review by AI test agents

After the LangGraph migration I ran three **Codex** agents in parallel, each in its own git worktree with a narrow brief (graph edge cases, HTTP/SSE contract, performance claims). Their rules were to add tests only and mark any bug they found as a strict `xfail` with a reproduction. They found **8 real bugs**, including auth outages returning HTTP 500, duplicate concurrent token checks, and a failure count that let malformed answers bypass the retry limit. I fixed all eight, and their reproductions now run as regression tests.

---

### Fine-tuning experiment

The router runs on every turn and picks one of three routes, which makes it the natural place to distill. `backend/finetune/` holds 60 labeled questions, a stratified SFT split built from the production prompt, a training script and a held-out comparison (accuracy, macro-F1, unsafe-direct count, latency). **Status: not run yet**, so there are no results to report. Once trained, a router plugs in through `OPENAI_ROUTER_MODEL`, with the prompted model as fallback. See [`backend/finetune/README.md`](backend/finetune/README.md).

---

## Performance engineering

Profiling the request path turned up the following. Each fix has a test or benchmark (`backend/perf/bench_turn.py`, simulated latency):

| Problem found | Fix | Result |
| --- | --- | --- |
| A new SQLAlchemy engine (connection pool), OpenAI client and Supabase client built **per chat request**, and never disposed | `Resources` built once in the FastAPI lifespan | 20 requests → 1 engine, 1 client |
| Supabase Auth called on every API request | 30-second verified-token cache plus single-flight for concurrent requests | 12-request burst → 1 upstream call |
| Router LLM call, then embedding, then search, all serial | Prefetch search runs alongside routing | 200 ms + 200 ms → **202 ms** |
| Deep research spent its first model call asking to search | Agent starts from the prefetched evidence | 2 model calls + 1 search → **1 + 0** |
| One neighbour query per search result (N+1) | One batched query | top_k round trips → 1 |
| HNSW `ef_search` (40) silently capped the 50-candidate search | Raised per query | Full candidate set returned |
| Every streamed token re-rendered and re-parsed the Markdown of the whole thread | Memoised messages | Only the streaming answer re-renders |
| The same query embedded repeatedly (cache lookup, prefetch, agent re-searches) | Embedding LRU with single-flight, shared by retrieval and the answer cache | Repeat and concurrent embeddings → 1 API call |
| Paraphrased questions re-ran the whole pipeline | Semantic answer cache with a metadata-safe key | Cache hit skips routing, retrieval and generation |
| Neighbour chunks fetched for candidates the reranker would discard | Rerank first, then read neighbours for the final top-k only | Fewer DB reads per search |
| Multi-part questions searched one sub-question per model step | Planner fans sub-queries out in parallel | N serial agent steps → 1 parallel step |
| LLM reranking took **14.3 s** p50: the fast model (`gpt-5-mini`) reasoned at default effort before ranking | Per-role reasoning effort: `minimal` for routing, planning, reranking and condensing; `low` for answers | Reranked retrieval **14.3 s → 2.2 s** (6.4×), same hit@5 |
| Every retrieval query paid three network round trips (pre-ping, `BEGIN`, `ROLLBACK`) to a remote Supabase region | Read-only autocommit pool with keepalives and recycling for retrieval; writes keep transactions | One query 308 → 78 ms; hybrid search **1.4 s → 617 ms** |
| 1536-d float32 embeddings plus HNSW put the database at 536 MB, over the 500 MB free tier | Migrated to pgvector `halfvec` (float16) and rebuilt HNSW | **536 → 302 MB**, index 207 → 113 MB, quality unchanged |
| Retriever and reranker built per request; docling (torch) needed to boot the API | Built once in the lifespan; ingest dependencies moved to an optional group | Lean API installs and test runs |

---

## How I built it with AI-assisted engineering

I used Claude Code and OpenAI Codex as implementation partners, with the context, plans and verification under my control. The repository is the record of that process.

**1. Context first.** Before writing code I wrote the [client brief](docs/client-brief.md) (who the users are, what they pay for, why trust matters) and the [architecture spec](docs/architecture.md) (service boundaries, request flow, streaming contract, data model, grounding policy). I wrote [`AGENTS.md`](AGENTS.md) plus per-service `backend/AGENTS.md` and `frontend/AGENTS.md` as standing instructions for any coding agent: the locked stack, the dependency policy (justify every runtime dependency in the commit message), a single settings module, async-only request paths, and required test coverage. Every agent session started from the same ground rules.

**2. A phased roadmap.** [`docs/todos.md`](docs/todos.md) breaks the product into vertical slices: foundation → auth → chat shell with a stubbed reply → ingestion → retrieval → agent and grounding → trust UI. Phase 3 deliberately shipped a fake assistant so the full stack (auth, persistence, streaming) was proven before any AI was added.

**3. A written plan per phase.** Each phase got an implementation plan in [`docs/superpowers/plans/`](docs/superpowers/plans/) with its goal, architecture, global constraints, and checkbox tasks, for example the [adaptive routing plan](docs/superpowers/plans/2026-08-01-adaptive-chat-routing.md) and the [agent and grounding plan](docs/superpowers/plans/2026-08-01-phase-6-agent-grounding.md). Agents executed against the plan, and I reviewed the diffs.

**4. Frontend → backend → RAG, in that order.** The frontend API layer (`env.ts` → `supabase.ts` → `http.ts` → `api.ts`) and the FastAPI auth boundary came first, then the chat shell, then Docling ingestion with table-aware chunking, then hybrid retrieval, then the agent and grounding, and finally the trust UI (live stages, citation chips, evidence rail).

**5. Test-first, small commits.** Most features landed as `feat:` commits paired with their tests, followed by targeted `fix:` commits from review, for example *"canonicalize grounded citation metadata"* and *"validate agent retrieval context"*.

**6. Architecture review and refactor.** Once the product worked, I ran a structured architecture review (Matt Pocock's *improve-codebase-architecture* method: find shallow modules, propose deeper ones). That led to the `Resources` seam and the LangGraph rewrite, which replaced 7 modules, 4 protocols and 3 threaded callbacks with one graph.

**7. Independent verification.** Parallel Codex agents in isolated worktrees attacked the new code, as described in [Independent review by AI test agents](#independent-review-by-ai-test-agents). The pattern throughout: AI writes code against explicit context and plans, and tests plus review decide what ships.

---

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, shadcn/ui, Vercel AI SDK (`useChat`), react-markdown + GFM |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, structlog, httpx |
| AI | LangChain (`langchain-openai`), LangGraph, LangSmith, OpenAI chat and embedding models |
| Data | Supabase Postgres, pgvector (HNSW), Postgres full-text search, Supabase Auth, row-level security |
| Ingestion | SEC EDGAR, Docling (HTML → Markdown, hybrid chunking), tiktoken |
| Quality | pytest, ruff, ESLint, TypeScript strict build |
| Hosting | Railway (two services) + hosted Supabase |

---

## Running locally

These commands assume a fresh checkout and can be copied as written. Secrets stay
in the ignored `.env` files; never put the service-role key, database URL, or
OpenAI key in `frontend/.env`.

### Prerequisites

- Python 3.12+
- `uv`
- Node.js and `pnpm`
- Supabase project
- OpenAI API key

### 1. Configure the backend

```bash
cd backend
cp .env.example .env
```

Edit `backend/.env` and set every placeholder below:

```text
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your-anon-public-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-secret-key
DATABASE_URL=postgresql://postgres:your-password@db.your-project-ref.supabase.co:5432/postgres
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_CHAT_MODEL=openai:gpt-5-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_EMBEDDING_DIMENSIONS=1536
ALLOWED_ORIGINS=http://localhost:5173
```

Install, migrate, and start the API:

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Verify it from another terminal:

```bash
curl http://localhost:8000/health
```

Backend environment variables:

| Variable | Purpose |
| --- | --- |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Public anon key for user-scoped requests |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend-only privileged Supabase key |
| `DATABASE_URL` | Direct Supabase Postgres connection string for Alembic/app DB access |
| `OPENAI_API_KEY` | OpenAI API key for embeddings and generation |
| `OPENAI_CHAT_MODEL` | Deep-research chat model, for example `openai:gpt-5-mini` |
| `OPENAI_FAST_MODEL` | Routing and quick-answer model, for example `openai:gpt-5-mini` |
| `OPENAI_EMBEDDING_MODEL` | Embedding model, default `text-embedding-3-small` |
| `OPENAI_EMBEDDING_DIMENSIONS` | Embedding dimension count, default `1536` |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins |
| `LANGSMITH_TRACING` | `true` to send a LangSmith trace per chat turn (default `false`) |
| `LANGSMITH_API_KEY` | Required when tracing is on |
| `LANGSMITH_PROJECT` | LangSmith project name, default `document-copilot` |

### Feature configuration

All optional; defaults shown. See `backend/.env.example`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `OPENAI_FALLBACK_MODEL` | unset | Model used when a primary times out, rate-limits or its circuit is open (unset: chat and fast models back each other up). |
| `OPENAI_FAST_REASONING_EFFORT` | `minimal` | Reasoning effort for the fast model's roles (routing, planning, reranking, condensing). Ignored by non-reasoning models. |
| `OPENAI_CHAT_REASONING_EFFORT` | `low` | Reasoning effort for the answering model. |
| `RERANKER` | `llm` | `llm`, `cross_encoder` (install `uv sync --group rerank`) or `none`. |
| `AGENTIC_PLANNING` | `true` | Decompose deep-research questions into parallel sub-query searches. |
| `GUARDRAILS_MODERATION` | `false` | Add an OpenAI moderation call to the input guard. |
| `SEMANTIC_CACHE` / `SEMANTIC_CACHE_THRESHOLD` | `true` / `0.95` | Answer cache for paraphrased questions (in-process). |
| `RATE_LIMIT_PER_MINUTE` / `RATE_LIMIT_BURST` / `MAX_CONCURRENT_TURNS` | `20` / `5` / `32` | Traffic control for `/chat/stream`. |
| `REQUIRE_RESEARCH_APPROVAL` / `APPROVAL_MIN_SUB_QUERIES` | `false` / `3` | Pause deep research with a large plan until an analyst approves it. |
| `OPENAI_ROUTER_MODEL` | unset | Dedicated (e.g. fine-tuned) router model; the fast model backs it up. |
| `LANGSMITH_TRACING` | `false` | Trace every turn to LangSmith. |

### 2. Configure the frontend

```bash
cd frontend
cp .env.example .env
```

Edit `frontend/.env` with browser-safe values only:

```text
VITE_API_BASE_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project-ref.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-public-key
```

Install and start the SPA:

```bash
cd frontend
pnpm install
pnpm dev
```

Open `http://localhost:5173`, create an email account, and sign in. If Supabase
email confirmation is enabled, confirm the address before signing in.

Frontend environment variables:

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | FastAPI backend URL |
| `VITE_SUPABASE_URL` | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Browser-safe Supabase anon key |

### 3. Load or update the filing corpus

SEC EDGAR requires a real contact in the User-Agent. Pass it through
`SEC_USER_AGENT` (it is never committed). From the repository root, download the
configured filings and regenerate normalized Markdown. Ingestion needs the
optional `ingest` dependency group (Docling pulls in torch, so the API does not):

```bash
uv sync --directory backend --group ingest
SEC_USER_AGENT="Document Copilot you@example.com" uv run data/download.py
uv run --directory backend python ../data/html_to_markdown/convert_html_to_markdown.py --overwrite
uv run --directory backend document-copilot-ingest --dry-run
```

Review the dry-run document/chunk counts and missing metadata. New accessions are
safe to upload idempotently; already-ingested accessions are skipped:

```bash
uv run --directory backend document-copilot-ingest --upload --yes
```

If conversion or chunking changed for an accession already in the database,
replace its document and chunks atomically:

```bash
uv run --directory backend document-copilot-ingest --upload --replace --yes
```

`--replace` regenerates embeddings and deletes/recreates matching accession rows,
so run the dry-run first. Use `--limit-documents 1 --limit-chunks 1` for the first
paid/database write in a new environment.

### 4. Run pilot checks

Run local checks with no database or network access:

```bash
cd backend
uv run pytest -m "not integration"
uv run ruff check .

cd ../frontend
pnpm lint
pnpm build
```

With the configured Supabase corpus and OpenAI account available, verify the live
schema/retrieval path and then run all ten client-brief questions. The JSON report
records model, total latency, time to the first live stage, answer, and citations
for every question:

```bash
cd backend
RUN_RETRIEVAL_INTEGRATION=1 uv run pytest tests/integration/test_live_system.py
uv run python smoke_assistance.py --output pilot-smoke-report.json
```

Review every answer in `pilot-smoke-report.json`; a smoke run is accepted only if
each factual answer has usable citations and question 10 refuses to claim that
generative AI caused margin improvement beyond what the filings establish.

## Quality Checks

Backend (the same steps CI runs on every pull request):

```bash
cd backend
uv run ruff check . && uv run ruff format --check .
uv run pytest -m "not integration"
uv run python -m evals.offline --markdown
```

Frontend:

```bash
cd frontend
pnpm lint
pnpm build
```

## Deployment

The intended production deployment is:

- Railway service for `backend/`
- Railway service for `frontend/`
- Hosted Supabase project for Auth and Postgres
- OpenAI API for embeddings and LLM calls

### 1. Prepare Supabase

1. Create a Supabase project.
2. Enable email auth.
3. Copy the project URL, anon key, and service role key.
4. Copy the direct Postgres connection string from project settings.
5. Run migrations from a trusted environment:

```bash
cd backend
uv run alembic upgrade head
```

### 2. Deploy Backend On Railway

Create a Railway service rooted at `backend/`.

Set these environment variables:

```text
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
DATABASE_URL=
OPENAI_API_KEY=
OPENAI_CHAT_MODEL=openai:gpt-5-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_EMBEDDING_DIMENSIONS=1536
ALLOWED_ORIGINS=https://your-frontend-domain
```

Use a production server command equivalent to:

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### 3. Deploy Frontend On Railway

Create a Railway service rooted at `frontend/`.

Set these environment variables:

```text
VITE_API_BASE_URL=https://your-backend-domain
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```

Build command:

```bash
pnpm install --frozen-lockfile && pnpm build
```

Serve the generated `dist/` directory with Railway's static hosting support or a small static file server configured by the deployment platform.

### 4. Ingest Documents

After the database schema is live, run ingestion from a secure environment that has backend secrets:

```bash
cd backend
uv run document-copilot-ingest --upload --yes
```

Do not run ingestion from the browser or expose ingestion credentials to the frontend.

## Security Notes

- `.env` files are intentionally ignored. Commit only `.env.example` files.
- Rotate any key that was ever committed locally or pushed to a remote.
- Keep the Supabase service role key and OpenAI API key backend-only.
- Use Supabase RLS policies for user-owned product data.
- Verify Supabase JWTs at the FastAPI boundary before any database, retrieval, or LLM work.
- Use the direct Supabase database URL for migrations, not the transaction pooler.


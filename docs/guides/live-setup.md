# Live setup and deployment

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


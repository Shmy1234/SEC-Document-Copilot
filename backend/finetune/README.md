# Router fine-tuning experiment

**Question:** can a small fine-tuned model replace the prompted router without
losing routing quality, and what does it save?

The router runs on every chat turn and only picks one of three labels
(`direct`, `quick_rag`, `deep_rag`). That makes it the best place in the system
to distill: a narrow, high-volume classification task with a long prompt.

## Method

1. **Data** — `data/router_labels.json`: 60 hand-labeled questions (12 direct,
   24 quick RAG, 24 deep RAG), each `direct` label with its reference answer.
2. **Split** — stratified and deterministic by question hash (45 train / 15
   validation), so every route is held out and nothing leaks between runs.
3. **Format** — OpenAI chat SFT examples built from the *production* routing
   prompt (`routing_messages`), with the assistant turn as the
   `ModelRouteDecision` JSON the app parses.
4. **Train** — `python -m finetune.train_router` (default base
   `gpt-4.1-nano-2025-04-14`, 3 epochs, seed 7).
5. **Evaluate** — `python -m finetune.eval_router --models <baseline>,<fine-tuned>`
   on the held-out split: accuracy, macro-F1, **unsafe direct** (a factual
   question sent to `direct`, which would skip retrieval), errors and p50/p95
   latency.
6. **Ship behind a fallback** — set `OPENAI_ROUTER_MODEL=openai:ft:...`. The
   distilled router gets its own circuit breaker and the prompted fast model as
   backup, and the deterministic gate in `routing.py` still blocks unsafe
   `direct` decisions.

```bash
cd backend
uv run python -m finetune.train_router --dry-run          # inspect the JSONL in finetune/out/
uv run python -m finetune.train_router                    # prints OPENAI_ROUTER_MODEL=...
uv run python -m finetune.eval_router --models openai:gpt-5-mini,openai:ft:...
```

## Results

Written to `results/router.md` by `eval_router`. Pending a training run.

## Limits

60 examples are enough to show the pipeline and catch gross regressions, not to
claim a production-grade classifier. The next step is mining real routed
questions from LangSmith traces, labelling them, and retraining.

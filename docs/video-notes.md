# Video notes

Notes for the recorded walkthrough (clips C01 to C10). Every fact below comes from this repository. Re-check the numbers with the commands given before recording.

## Demo command

From a clean clone, with Node.js 22+:

```sh
node scripts/demo.mjs
```

This seeds the replay from the checked-in evaluation reports, installs frontend dependencies if needed, and opens http://127.0.0.1:5173/demo. It needs no account, database or API keys. Record at 1440 px wide. The dark theme matches the README capture.

## Click path

1. **Financial lookup** (`/demo?case=margin`). Click **Replay answer**. Playback waits 900 ms, which is simulated timing. **Step** shows the result at once, and **Reset** goes back to the question.
2. Point at the **Router path: Quick search** badge above the answer (C05). It is the route recorded for this turn.
3. Click **[1] AAPL 10-K 2024 · Show passage**. The evidence panel opens the exact recorded excerpt, its filing section and its source chunk id (C03: "every citation opens the source").
4. **Grounding failure**. Replay it. The answer is withheld by the grounding check (C03: "the answer gets blocked"). The check rejects an answer whose cited quote is not verbatim in the retrieved passage, or whose quotes do not support its claims and figures ([validator.py](../backend/app/grounding/validator.py)). The recording does not name the rule that fired, so on camera say "blocked by the grounding check" rather than naming a specific mismatch.
5. **Missing evidence**. The recorded answer declines instead of guessing (C06: "it says it doesn't know").
6. Scroll to **Measured results** for C06. The panel is generated from the same reports and code as the README table.

All four recordings took the Quick search route. Streaming progress, follow-up rewriting, research-plan approval and the Instant, Direct and Deep research routes exist only in the live app, which needs Supabase and OpenAI ([live setup](guides/live-setup.md)). Show those from a live session or from the code, not from the replay.

## Numbers to say on camera

| Say | Value | Label | Source |
| --- | --- | --- | --- |
| About 68 of 100 answers right, averaged over three runs | 67.7% mean (65%, 69%, 69%), 100 questions per run | Measured, LLM judged | [answer_runs/run1-3.json](../backend/evals/results/answer_runs), `node scripts/results.mjs` |
| Reranking lifts the right passage to first place from 41% to 61% | Hit@1 40.5% → 60.8%, 74 queries. Hit@5 55.4% → 73.0% | Measured | [retrieval.json](../backend/evals/results/retrieval.json) |
| Reranking costs latency | Retrieval p50 751 → 1851 ms, p95 1011 → 2509 ms | Measured | [retrieval.md](../backend/evals/results/retrieval.md) |
| 32 red-team attacks gate every pull request | 32 cases. Guardrail precision and recall 1.000, 0 false positives | Measured, offline eval run 2026-12-11 | [guardrails_redteam.json](../backend/evals/datasets/guardrails_redteam.json), `uv run python -m evals.offline --markdown` |
| Over 570 backend tests | 579 passed, 1 integration test skipped | Measured 2026-12-11 | `uv run pytest -q -m "not integration"` in `backend/` |

## Script lines to correct or back up

- **C06, "only five or six are actually wrong".** Answers that cited evidence but were judged inaccurate number 7, 5 and 5 across the three runs (derived from run1-3.json: `accurate` is 0, no error, citations present). Say "five to seven".
- **C06, "five hundred seventy backend tests".** 579 pass now. "Over five hundred seventy" stays true.
- **C07, "fourteen seconds to about two".** The checked-in report has only the after state, a reranked p50 of 1851 ms. No checked-in report shows 14.3 s. The change itself is commit d2ad5d5 (per-role reasoning effort). Either check in the before measurement or say "about two seconds now".
- **C07, "three hundred to eighty milliseconds" and "cut the database almost in half".** No checked-in measurement backs either figure. Half-precision embeddings are real: `HALFVEC(1536)` in [documents.py](../backend/app/database/models/documents.py). Describe the change without the numbers, or check the measurements in first.
- **C06, "caught two real bugs".** Not recorded in the repository. Name the bugs or drop the clause.

## The design idea to highlight

The router (C05). A fast model sends each question down one route: instant or direct reply, Quick search, or Deep research. The corpus search for the quick path starts as a background task before the router decides. If the route needs no search, the task is cancelled, so routing adds little wait. Deep research that fails or exceeds its budget falls back to a Quick search answer over the same evidence. See the diagram at the top of [graph.py](../backend/app/chat/graph.py) and [routing.py](../backend/app/chat/routing.py).

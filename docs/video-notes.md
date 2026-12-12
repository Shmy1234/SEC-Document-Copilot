# Video notes

Notes for the recorded walkthrough (clips C01 to C10). Every fact below comes from this repository. Re-check the numbers with the commands given before recording.

## Demo command

From a clean clone, with Node.js 22+:

```sh
node scripts/demo.mjs
```

This seeds the replay from the checked-in evaluation reports, installs frontend dependencies if needed, and opens http://127.0.0.1:5173/demo. It needs no account, database or API keys. Record at 1440 px wide. The app ships one ivory and oxblood palette that matches the README capture.

## Click path

1. **Instant** (`/demo?case=instant`). Click **Step** to reveal **Router path: Instant** and the no-search reply. Point out the **simulated replay** label. **Direct** (`?case=direct`) shows product guidance with the same no-retrieval behavior. These are scripted examples of two distinct router paths (C05).
2. **Financial lookup** (`?case=margin`). Click **Replay answer**. Playback waits 900 ms, which is simulated timing. **Step** shows the result at once; **Reset** returns to the question. Point at **Router path: Quick search**, which is recorded for this evaluated turn.
3. Click **[1] AAPL 10-K 2024 · Show passage**. The evidence panel opens the exact recorded excerpt, filing section and source chunk id (C03).
4. **Deep research** (`?case=deep`). Click **Step**. Show **Router path: Deep research**, the three research steps and the two-filing synthesis. Open the Apple citation, then the Microsoft citation (or use **Next citation**). This is a **simulated replay** of the research workflow using unchanged excerpts from the two evaluated answers. No searches, plan approval or model calls run during playback. Do not describe this synthesis as an evaluated answer or its playback delay as measured latency.
5. **Grounding failure** (`?case=blocked`). Replay it. The evaluated answer is withheld by the grounding check (C03). The check rejects an answer whose cited quote is not verbatim in the retrieved passage, or whose quotes do not support its claims and figures ([validator.py](../backend/app/grounding/validator.py)). The recording does not name the rule that fired; say "blocked by the grounding check" on camera.
6. **Missing evidence** (`?case=missing`). The evaluated answer declines instead of guessing (C06).
7. Scroll to **Measured results** for C06. This unchanged panel is generated strictly from checked-in evaluation reports through `scripts/results.mjs`. Simulated replay cases contribute no metrics.

All four original evaluation recordings remain unchanged and took Quick search. Instant, Direct and Deep research are labeled scripted simulations, separate from the evaluation recordings and measured results. Live streaming, follow-up rewriting, plan approval and actual routed execution require Supabase and OpenAI ([live setup](guides/live-setup.md)). At 1440 px the replay history, answer and source passage sit side by side; scroll as needed for the research steps and results.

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

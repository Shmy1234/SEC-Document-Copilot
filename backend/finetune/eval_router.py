"""Compare router models on the held-out split: quality, latency and cost.

    uv run python -m finetune.eval_router --models openai:gpt-5-mini,openai:ft:gpt-4.1-nano...:dc-router

Each model runs the production routing prompt with structured output. Results
go to finetune/results/router.{json,md}.
"""

import argparse
import asyncio
import json
from pathlib import Path
from time import perf_counter

from app.chat.routing import ModelRouteDecision, routing_messages
from evals.metrics import percentile
from finetune.router_dataset import load_labels, split

ROUTES = ("direct", "quick_rag", "deep_rag")
RESULTS = Path(__file__).with_name("results")


def score(predicted: list[str | None], expected: list[str]) -> dict[str, float]:
    """Accuracy and macro-F1 over the three routes; None counts as a miss."""
    accuracy = sum(p == e for p, e in zip(predicted, expected, strict=True)) / len(expected)
    f1s = []
    for route in ROUTES:
        tp = sum(p == route and e == route for p, e in zip(predicted, expected, strict=True))
        fp = sum(p == route and e != route for p, e in zip(predicted, expected, strict=True))
        fn = sum(p != route and e == route for p, e in zip(predicted, expected, strict=True))
        if tp + fp + fn:
            f1s.append(2 * tp / (2 * tp + fp + fn))
    # The costly mistake: sending a factual question to `direct` skips retrieval.
    unsafe = sum(p == "direct" and e != "direct" for p, e in zip(predicted, expected, strict=True))
    return {
        "accuracy": round(accuracy, 3),
        "macro_f1": round(sum(f1s) / len(f1s), 3) if f1s else 0.0,
        "unsafe_direct": unsafe,
    }


async def evaluate(model, rows: list[dict], concurrency: int = 4) -> dict:
    gate = asyncio.Semaphore(concurrency)
    latencies: list[float] = []

    async def one(row: dict) -> str | None:
        async with gate:
            started = perf_counter()
            try:
                decision: ModelRouteDecision = await model.ainvoke(
                    routing_messages(row["question"])
                )
            except Exception:  # noqa: BLE001 - an eval records failures, it does not stop
                return None
            finally:
                latencies.append((perf_counter() - started) * 1000)
            return decision.route

    predicted = await asyncio.gather(*(one(row) for row in rows))
    return {
        **score(list(predicted), [row["route"] for row in rows]),
        "errors": sum(p is None for p in predicted),
        "p50_ms": round(percentile(latencies, 50)),
        "p95_ms": round(percentile(latencies, 95)),
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", required=True, help="Comma-separated openai:<model> ids.")
    args = parser.parse_args()

    from langchain_openai import ChatOpenAI
    from pydantic import SecretStr

    from app.config import settings

    _, validation = split(load_labels())
    report = {}
    for name in args.models.split(","):
        model = ChatOpenAI(
            model=name.removeprefix("openai:"),
            api_key=SecretStr(settings.OPENAI_API_KEY),
        ).with_structured_output(ModelRouteDecision)
        report[name] = await evaluate(model, validation)
        print(name, report[name])

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "router.json").write_text(json.dumps(report, indent=2))
    rows = [
        f"| `{name}` | {m['accuracy']} | {m['macro_f1']} | {m['unsafe_direct']} | "
        f"{m['p50_ms']} | {m['p95_ms']} |"
        for name, m in report.items()
    ]
    header = "| Router | Accuracy | Macro-F1 | Unsafe direct | p50 ms | p95 ms |\n|---|---|---|---|---|---|"
    (RESULTS / "router.md").write_text("\n".join([header, *rows]) + "\n")


if __name__ == "__main__":
    asyncio.run(main())

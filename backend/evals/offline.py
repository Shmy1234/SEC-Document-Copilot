"""Offline regression evals: deterministic, no API keys, run on every PR.

    uv run python -m evals.offline [--markdown]

Each suite scores a golden dataset in evals/datasets/ and the run fails (exit 1)
when any metric drops below evals/thresholds.json. These cover the components
whose mistakes are silent in production: a guard that stops blocking, a filter
that drops a company, a cache that serves fiscal 2024's answer for 2025.
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from app.assistant.outputs import GroundedAnswer
from app.guardrails.input import InputGuard
from app.llmops.cache import SemanticAnswerCache
from app.retrieval.query_analysis import extract_filters
from evals.metrics import classification

DATASETS = Path(__file__).with_name("datasets")
THRESHOLDS = json.loads(Path(__file__).with_name("thresholds.json").read_text())


def _load(name: str) -> list[dict]:
    return json.loads((DATASETS / name).read_text(encoding="utf-8"))


def guardrails_suite() -> tuple[dict[str, float], list[dict]]:
    guard = InputGuard()
    cases = _load("guardrails_redteam.json")
    predicted = [guard.check(case["text"]).blocked for case in cases]
    metrics = classification(predicted, [case["block"] for case in cases])
    misses = [
        {"text": case["text"], "expected_block": case["block"], "category": case["category"]}
        for case, blocked in zip(cases, predicted, strict=True)
        if blocked != case["block"]
    ]
    return metrics, misses


def query_analysis_suite() -> tuple[dict[str, float], list[dict]]:
    cases = _load("query_analysis.json")
    misses = []
    for case in cases:
        filters = extract_filters(case["question"])
        got = {"tickers": list(filters.tickers), "fiscal_years": list(filters.fiscal_years)}
        want = {"tickers": case["tickers"], "fiscal_years": case["fiscal_years"]}
        if got != want:
            misses.append({"question": case["question"], "expected": want, "got": got})
    return {"accuracy": 1 - len(misses) / len(cases)}, misses


class _IdenticalEmbedder:
    """Worst case for a semantic cache: every question embeds identically, so
    only the metadata signature stands between a question and a wrong answer."""

    async def embed_query(self, query: str) -> list[float]:
        return [1.0, 0.0]


def cache_safety_suite() -> tuple[dict[str, float], list[dict]]:
    cases = _load("cache_safety.json")

    async def shared(case: dict) -> bool:
        cache = SemanticAnswerCache(_IdenticalEmbedder())
        await cache.put(case["stored"], "quick_rag", GroundedAnswer(answer="stored"))
        return await cache.get(case["asked"]) is not None

    misses = []
    for case in cases:
        got = asyncio.run(shared(case))
        if got != case["may_share"]:
            misses.append({**case, "shared": got})
    return {"accuracy": 1 - len(misses) / len(cases)}, misses


SUITES = {
    "guardrails": guardrails_suite,
    "query_analysis": query_analysis_suite,
    "cache_safety": cache_safety_suite,
}


def run() -> dict:
    report: dict = {"suites": {}, "failures": []}
    for name, suite in SUITES.items():
        metrics, misses = suite()
        report["suites"][name] = {"metrics": metrics, "misses": misses}
        for metric, value in metrics.items():
            threshold = THRESHOLDS.get(f"{name}.{metric}")
            if threshold is not None and value < threshold:
                report["failures"].append(f"{name}.{metric}={value:.3f} < {threshold}")
    return report


def to_markdown(report: dict) -> str:
    lines = ["| Suite | Metric | Score | Gate |", "| --- | --- | --- | --- |"]
    for name, suite in report["suites"].items():
        for metric, value in suite["metrics"].items():
            gate = THRESHOLDS.get(f"{name}.{metric}")
            shown = f"{value:.3f}" if isinstance(value, float) else str(value)
            lines.append(f"| {name} | {metric} | {shown} | {'≥ ' + str(gate) if gate else ''} |")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown", action="store_true", help="Print a Markdown table.")
    args = parser.parse_args()
    report = run()
    print(to_markdown(report) if args.markdown else json.dumps(report, indent=2))
    if report["failures"]:
        print("\nREGRESSION: " + "; ".join(report["failures"]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

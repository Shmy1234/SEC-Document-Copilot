"""Live retrieval benchmark: hybrid search with and without reranking.

    uv run python -m evals.retrieval_eval [--rerankers none,llm,cross_encoder] [--self-query]

Queries come from two sets: the 20 hand-written keyword queries, and the
answerable questions in answer_golden.json (built from real passages by
build_golden.py). A retrieved chunk is relevant when it belongs to an expected
company and either contains every keyword group (any synonym per group) or
contains the question's verbatim answer span.
Reports hit@1/hit@5, MRR, nDCG@10 and p50/p95 latency per configuration and
writes evals/results/retrieval.{json,md}. Needs the corpus database and an
OpenAI key (.env).
"""

import argparse
import asyncio
import json
from pathlib import Path
from time import perf_counter

from app.config import settings
from app.resources import build_resources
from app.retrieval.query_analysis import extract_filters
from app.retrieval.rerank import CrossEncoderReranker, LLMReranker
from app.retrieval.retriever import DocumentRetriever
from evals.metrics import hit_at_k, ndcg_at_k, percentile, reciprocal_rank

DATASETS = Path(__file__).with_name("datasets")
KEYWORD_CASES = json.loads((DATASETS / "retrieval_golden.json").read_text())
# Only distinctive spans: one found in many chunks would count unrelated chunks as hits.
MAX_SPAN_MATCHES = 3
ANSWER_CASES = [
    {"query": case["question"], "tickers": [case["ticker"]], "answer_span": case["answer_span"]}
    for case in json.loads((DATASETS / "answer_golden.json").read_text())
    if case["kind"] == "answerable" and case["span_matches"] <= MAX_SPAN_MATCHES
]
GOLDEN = KEYWORD_CASES + ANSWER_CASES
RESULTS = Path(__file__).with_name("results")
TOP_K = 10


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def is_relevant(text: str, ticker: str, case: dict) -> bool:
    if ticker not in case["tickers"]:
        return False
    if "answer_span" in case:
        return _norm(case["answer_span"]) in _norm(text)
    text = text.casefold()
    return all(any(keyword in text for keyword in group) for group in case["keywords"])


async def evaluate(retriever: DocumentRetriever, *, self_query: bool) -> dict:
    rows, latencies = [], []
    for case in GOLDEN:
        started = perf_counter()
        passages = await retriever.retrieve(
            case["query"],
            top_k=TOP_K,
            candidate_k=50,
            filters=extract_filters(case["query"]) if self_query else None,
            relax_filters=self_query,
        )
        latencies.append((perf_counter() - started) * 1000)
        relevant = [is_relevant(p.center.chunk.text, p.center.chunk.ticker, case) for p in passages]
        rows.append(relevant)
    n = len(rows)
    return {
        "queries": n,
        "hit@1": round(sum(hit_at_k(r, 1) for r in rows) / n, 3),
        "hit@5": round(sum(hit_at_k(r, 5) for r in rows) / n, 3),
        "mrr": round(sum(reciprocal_rank(r) for r in rows) / n, 3),
        "ndcg@10": round(sum(ndcg_at_k(r, 10) for r in rows) / n, 3),
        "p50_ms": round(percentile(latencies, 50)),
        "p95_ms": round(percentile(latencies, 95)),
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerankers", default="none,llm")
    parser.add_argument("--self-query", action="store_true", help="Apply metadata filters.")
    args = parser.parse_args()

    resources = build_resources(settings)
    try:
        embedder = resources.retriever.embedder
        rerankers = {
            "none": None,
            "llm": LLMReranker(resources.models.rerank) if resources.models.rerank else None,
            "cross_encoder": CrossEncoderReranker(settings.CROSS_ENCODER_MODEL),
        }
        report = {}
        for name in args.rerankers.split(","):
            retriever = DocumentRetriever(
                # The production retriever's read-only pool, so latency matches serving.
                session_factory=resources.retriever.session_factory,
                embedder=embedder,
                reranker=rerankers[name],
            )
            label = f"hybrid+{name}" + ("+self_query" if args.self_query else "")
            report[label] = await evaluate(retriever, self_query=args.self_query)
            print(label, report[label])
    finally:
        await resources.aclose()

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "retrieval.json").write_text(json.dumps(report, indent=2))
    header = (
        "| Config | Queries | hit@1 | hit@5 | MRR | nDCG@10 | p50 ms | p95 ms |\n"
        "|---|---|---|---|---|---|---|---|"
    )
    lines = [
        f"| {label} | {m['queries']} | {m['hit@1']} | {m['hit@5']} | {m['mrr']} | {m['ndcg@10']} | "
        f"{m['p50_ms']} | {m['p95_ms']} |"
        for label, m in report.items()
    ]
    (RESULTS / "retrieval.md").write_text("\n".join([header, *lines]) + "\n")


if __name__ == "__main__":
    asyncio.run(main())

"""Evaluate the chat turn graph against live services, optionally in LangSmith.

    uv run python -m evals.run_eval                 # local report only
    uv run python -m evals.run_eval --langsmith     # upload dataset + experiment
    uv run python -m evals.run_eval --judge         # add LLM-as-judge metrics
    uv run python -m evals.run_eval --suite answers --judge   # answer accuracy, 100 questions

Runs the real LangGraph turn (routing, hybrid retrieval, research loop,
grounding) without persisting chats, then scores each answer.
"""

import argparse
import asyncio
import json
from pathlib import Path
from time import perf_counter

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.chat.graph import TurnContext, turn_graph
from app.chat.stages import error_code_for
from app.config import settings
from app.resources import build_resources
from evals.cases import SUITES
from evals.scoring import EVALUATORS, summarize

DATASET_NAMES = {"core": "document-copilot-turns", "answers": "document-copilot-answers"}


async def answer(inputs: dict, context: TurnContext) -> dict:
    started = perf_counter()
    route, stages, final = None, [], None
    try:
        async for part in turn_graph.astream(
            {"question": inputs["question"]},
            context=context,
            stream_mode=["custom", "updates"],
            version="v2",
        ):
            if part["type"] == "custom":
                stages += [part["data"]["stage"]] if "stage" in part["data"] else []
                route = part["data"].get("route", route)
            else:
                for update in part["data"].values():
                    if update and "answer" in update:
                        final = update["answer"]
    except Exception as error:  # noqa: BLE001 - an eval records failures, it does not stop
        return {"route": route, "error": error_code_for(error), "latency_ms": _ms(started)}
    return {
        "route": route,
        "answer": final.answer,
        "citations": [c.model_dump(mode="json") for c in final.citations],
        "stages": stages,
        "latency_ms": _ms(started),
    }


def _ms(started: float) -> int:
    return round((perf_counter() - started) * 1000)


class Verdict(BaseModel):
    score: float = Field(ge=0, le=1)
    reason: str


FAITHFULNESS_RUBRIC = (
    "Grade whether every factual claim in ANSWER is supported by QUOTES. "
    "Unsupported numbers or entities score 0. Score 1 only if all claims are supported."
)
CORRECTNESS_RUBRIC = (
    "Compare ANSWER with REFERENCE for QUESTION. 1: ANSWER states the same key fact as "
    "REFERENCE (wording and rounding may differ; extra correct detail is fine). 0.5: partly "
    "right or vague. 0: wrong, missing the key fact, or contradicting REFERENCE. If REFERENCE "
    "says the information is unavailable, score 1 only if ANSWER declines and invents nothing."
)
RELEVANCE_RUBRIC = (
    "Grade whether ANSWER directly addresses QUESTION. 1: fully answers it, or correctly "
    "says the corpus lacks evidence. 0.5: partially. 0: off-topic or evasive."
)


def is_accurate(correctness: float, outputs: dict, expected: dict) -> int:
    """The headline metric: fully correct, with citations on an answer and none on a refusal."""
    cited = bool(outputs.get("citations"))
    citation_ok = not cited if expected.get("requires_refusal") else cited
    return int(correctness == 1 and citation_ok)


def judge_evaluator():
    """LLM-as-judge: faithfulness (answer vs its own quotes) and answer relevance.

    The judge sees only the answer, the question and the quoted evidence, never
    the retrieval context, so it grades what the user would actually read.
    """
    from langchain_openai import ChatOpenAI

    from app.assistant.models import is_reasoning_model

    name = settings.OPENAI_CHAT_MODEL
    # Reasoning models only accept the default temperature.
    tuning = {"reasoning_effort": "low"} if is_reasoning_model(name) else {"temperature": 0}
    model = ChatOpenAI(
        model=name.removeprefix("openai:"), api_key=settings.OPENAI_API_KEY, **tuning
    ).with_structured_output(Verdict)

    async def grade(rubric: str, payload: dict) -> Verdict:
        return await model.ainvoke([SystemMessage(rubric), HumanMessage(json.dumps(payload))])

    async def llm_judge(run, example) -> dict:
        outputs = run.outputs if hasattr(run, "outputs") else run
        inputs = example.inputs if hasattr(example, "inputs") else example["inputs"]
        expected = (
            example.outputs if hasattr(example, "outputs") else example.get("outputs")
        ) or {}
        reference = expected.get("reference_answer")
        if outputs.get("error"):
            # On the answer suite a failed turn answered nothing: wrong, not skipped.
            failed = [{"key": "accurate", "score": 0, "comment": outputs["error"]}]
            return {"results": failed if reference else []}
        results = []
        if reference:
            verdict = await grade(
                CORRECTNESS_RUBRIC,
                {
                    "question": inputs["question"],
                    "reference": reference,
                    "answer": outputs.get("answer"),
                },
            )
            results += [
                {"key": "answer_correct", "score": verdict.score, "comment": verdict.reason},
                {"key": "accurate", "score": is_accurate(verdict.score, outputs, expected)},
            ]
        quotes = [c["quoted_text"] for c in outputs.get("citations", [])]
        if quotes:
            verdict = await grade(
                FAITHFULNESS_RUBRIC, {"answer": outputs.get("answer"), "quotes": quotes}
            )
            results.append(
                {"key": "faithfulness", "score": verdict.score, "comment": verdict.reason}
            )
        verdict = await grade(
            RELEVANCE_RUBRIC,
            {"question": inputs["question"], "answer": outputs.get("answer")},
        )
        results.append(
            {"key": "answer_relevance", "score": verdict.score, "comment": verdict.reason}
        )
        return {"results": results}

    return llm_judge


async def run_local(
    cases: list[dict], context: TurnContext, judge, concurrency: int = 4
) -> list[dict]:
    gate = asyncio.Semaphore(concurrency)

    async def run_case(case: dict) -> dict:
        async with gate:
            outputs = await answer(case["inputs"], context)
            scores = [evaluator(outputs, case["outputs"]) for evaluator in EVALUATORS]
            if judge is not None:
                scores.extend((await judge(outputs, case))["results"])
        print(
            f"{case['inputs']['question'][:60]:<60} {outputs.get('route')} {outputs['latency_ms']}ms"
        )
        return {"question": case["inputs"]["question"], "outputs": outputs, "scores": scores}

    return list(await asyncio.gather(*(run_case(case) for case in cases)))


async def run_langsmith(suite: str, context: TurnContext, judge) -> None:
    from langsmith import Client
    from langsmith.evaluation import aevaluate

    client = Client(api_key=settings.LANGSMITH_API_KEY, api_url=settings.LANGSMITH_ENDPOINT)
    cases, dataset_name = SUITES[suite], DATASET_NAMES[suite]
    if not client.has_dataset(dataset_name=dataset_name):
        dataset = client.create_dataset(dataset_name, description=f"Document Copilot {suite} evals")
        client.create_examples(
            dataset_id=dataset.id,
            inputs=[case["inputs"] for case in cases],
            outputs=[case["outputs"] for case in cases],
        )

    def wrap(evaluator):
        def run_evaluator(run, example):
            return evaluator(run.outputs, example.outputs)

        run_evaluator.__name__ = evaluator.__name__
        return run_evaluator

    evaluators = [wrap(e) for e in EVALUATORS] + ([judge] if judge else [])
    await aevaluate(
        lambda inputs: answer(inputs, context),
        data=dataset_name,
        evaluators=evaluators,
        experiment_prefix=f"{suite}-rerank-{settings.RERANKER}",
        metadata={
            "chat_model": settings.OPENAI_CHAT_MODEL,
            "fast_model": settings.OPENAI_FAST_MODEL,
            "fallback_model": settings.OPENAI_FALLBACK_MODEL,
            "reranker": settings.RERANKER,
            "agentic_planning": settings.AGENTIC_PLANNING,
        },
        max_concurrency=2,
        client=client,
    )


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--langsmith", action="store_true", help="Upload to LangSmith.")
    parser.add_argument("--judge", action="store_true", help="Add an LLM faithfulness judge.")
    parser.add_argument("--output", type=Path, help="Write the local report as JSON.")
    parser.add_argument("--suite", choices=sorted(SUITES), default="core")
    parser.add_argument("--concurrency", type=int, default=4)
    args = parser.parse_args()

    resources = build_resources(settings)
    try:
        context = TurnContext(
            models=resources.models,
            retriever=resources.retriever,
        )
        judge = judge_evaluator() if args.judge else None
        if args.langsmith:
            await run_langsmith(args.suite, context, judge)
            return
        rows = await run_local(SUITES[args.suite], context, judge, args.concurrency)
        report = {"summary": summarize(rows), "rows": rows}
        print(json.dumps(report["summary"], indent=2))
        if args.output:
            args.output.write_text(json.dumps(report, indent=2))
    finally:
        await resources.aclose()


if __name__ == "__main__":
    asyncio.run(main())

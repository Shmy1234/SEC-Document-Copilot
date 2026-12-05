import asyncio
from uuid import uuid4

from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from app.llmops.usage import TurnUsage, UsageTracker, price_for


def _result(model: str, input_tokens: int, output_tokens: int) -> LLMResult:
    message = AIMessage(
        content="",
        usage_metadata={
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        },
    )
    return LLMResult(
        generations=[[ChatGeneration(message=message)]], llm_output={"model_name": model}
    )


def test_prices_dated_snapshots_by_longest_prefix() -> None:
    assert price_for("gpt-5-mini-2025-08-07") == (0.25, 2.00)
    assert price_for("gpt-5-2025-08-07") == (1.25, 10.00)
    assert price_for("some-new-model") == (0.0, 0.0)


def test_cost_sums_every_call_across_models() -> None:
    usage = TurnUsage()
    usage.add("gpt-5-mini", 1_000_000, 0)
    usage.add("gpt-5", 0, 100_000)
    usage.add("gpt-5", 0, 100_000)
    summary = usage.summary()
    assert summary["llm_calls"] == 3
    assert summary["cost_usd"] == 0.25 + 2.0


def test_tracker_reads_usage_metadata_from_llm_results() -> None:
    tracker = UsageTracker()
    tracker.on_llm_end(_result("gpt-5-mini", 1200, 300), run_id=uuid4())
    tracker.on_llm_end(LLMResult(generations=[[]]), run_id=uuid4())
    assert tracker.usage.summary()["input_tokens"] == 1200
    assert tracker.usage.summary()["output_tokens"] == 300


def test_tracker_sees_calls_made_inside_a_runnable() -> None:
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

    class Metered(GenericFakeChatModel):
        def _generate(self, *args, **kwargs):
            result = super()._generate(*args, **kwargs)
            result.generations[0].message.usage_metadata = {
                "input_tokens": 10,
                "output_tokens": 5,
                "total_tokens": 15,
            }
            return result

    tracker = UsageTracker()
    model = Metered(messages=iter([AIMessage(content="hi")]))
    asyncio.run(model.ainvoke("q", config={"callbacks": [tracker]}))
    assert tracker.usage.summary()["llm_calls"] == 1

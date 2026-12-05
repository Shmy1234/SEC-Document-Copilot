"""Token and dollar accounting per chat turn.

A LangChain callback sees every model call in the turn (router, planner,
reranker, research steps, fallbacks), so the persisted cost is the real cost of
the answer, not an estimate from one call.
"""

from dataclasses import dataclass, field
from threading import Lock
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

# USD per 1M tokens (input, output): OpenAI list prices. Unknown models are
# counted in tokens and priced at 0 so a new model never breaks a turn.
MODEL_PRICES: dict[str, tuple[float, float]] = {
    "gpt-5": (1.25, 10.00),
    "gpt-5-mini": (0.25, 2.00),
    "gpt-5-nano": (0.05, 0.40),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1-nano": (0.10, 0.40),
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
}


def price_for(model: str) -> tuple[float, float]:
    # Dated snapshots ("gpt-5-mini-2025-08-07") price as their base model; the
    # longest matching prefix wins so gpt-5-mini is not priced as gpt-5.
    matches = [name for name in MODEL_PRICES if model.startswith(name)]
    return MODEL_PRICES[max(matches, key=len)] if matches else (0.0, 0.0)


@dataclass
class ModelUsage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class TurnUsage:
    by_model: dict[str, ModelUsage] = field(default_factory=dict)

    def add(self, model: str, input_tokens: int, output_tokens: int) -> None:
        usage = self.by_model.setdefault(model, ModelUsage())
        usage.calls += 1
        usage.input_tokens += input_tokens
        usage.output_tokens += output_tokens

    @property
    def cost_usd(self) -> float:
        total = 0.0
        for model, usage in self.by_model.items():
            input_price, output_price = price_for(model)
            total += (usage.input_tokens * input_price + usage.output_tokens * output_price) / 1e6
        return round(total, 6)

    def summary(self) -> dict[str, Any]:
        return {
            "llm_calls": sum(u.calls for u in self.by_model.values()),
            "input_tokens": sum(u.input_tokens for u in self.by_model.values()),
            "output_tokens": sum(u.output_tokens for u in self.by_model.values()),
            "cost_usd": self.cost_usd,
            "models": sorted(self.by_model),
        }


class UsageTracker(BaseCallbackHandler):
    """Collects usage from every chat-model call in one turn."""

    # Counting tokens is cheap; running inline avoids a thread hop per model call
    # that would otherwise delay every LLM request in the turn.
    run_inline = True

    def __init__(self) -> None:
        self.usage = TurnUsage()
        self._lock = Lock()

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        model_name = (response.llm_output or {}).get("model_name")
        for generations in response.generations:
            for generation in generations:
                message = getattr(generation, "message", None)
                metadata = getattr(message, "usage_metadata", None)
                if not metadata:
                    continue
                model = (
                    model_name
                    or (getattr(message, "response_metadata", None) or {}).get("model_name")
                    or "unknown"
                )
                with self._lock:
                    self.usage.add(
                        model,
                        int(metadata.get("input_tokens", 0)),
                        int(metadata.get("output_tokens", 0)),
                    )

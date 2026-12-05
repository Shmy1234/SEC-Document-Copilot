import pytest
from langchain_core.runnables.fallbacks import RunnableWithFallbacks

from app.assistant.models import _chat_model, build_chat_models, is_reasoning_model
from app.config import Settings
from app.llm.resilience import CircuitBreakerRunnable


def _settings(**overrides) -> Settings:
    return Settings(_env_file=None, **overrides)


def test_every_role_has_a_fallback_when_models_differ() -> None:
    models = build_chat_models(
        _settings(OPENAI_CHAT_MODEL="openai:gpt-5", OPENAI_FAST_MODEL="openai:gpt-5-mini")
    )
    for role in (models.route, models.quick_answer, models.research):
        assert isinstance(role, RunnableWithFallbacks)
        assert isinstance(role.runnable, CircuitBreakerRunnable)


def test_roles_on_the_same_model_share_one_breaker() -> None:
    models = build_chat_models(
        _settings(OPENAI_CHAT_MODEL="openai:gpt-5", OPENAI_FAST_MODEL="openai:gpt-5-mini")
    )
    assert models.route.runnable.breaker is models.quick_answer.runnable.breaker
    assert models.route.runnable.breaker is not models.research.runnable.breaker


def test_no_self_fallback_when_one_model_serves_every_role() -> None:
    models = build_chat_models(
        _settings(OPENAI_CHAT_MODEL="openai:gpt-5-mini", OPENAI_FAST_MODEL="openai:gpt-5-mini")
    )
    assert isinstance(models.research, CircuitBreakerRunnable)


def test_explicit_fallback_model_must_be_an_openai_model() -> None:
    with pytest.raises(ValueError):
        _settings(OPENAI_FALLBACK_MODEL="gpt-4o")


def test_blank_fallback_model_means_unset() -> None:
    assert _settings(OPENAI_FALLBACK_MODEL="  ").OPENAI_FALLBACK_MODEL is None


@pytest.mark.parametrize(
    ("model", "reasoning"),
    [
        ("openai:gpt-5-mini", True),
        ("openai:o4-mini", True),
        ("openai:gpt-4.1-mini", False),
        ("openai:ft:gpt-4.1-nano-2025-04-14:org:dc-router:abc", False),
    ],
)
def test_reasoning_models_are_detected(model: str, reasoning: bool) -> None:
    assert is_reasoning_model(model) is reasoning


def test_fast_roles_think_less_than_the_answering_model() -> None:
    settings = _settings(
        OPENAI_CHAT_MODEL="openai:gpt-5",
        OPENAI_FAST_MODEL="openai:gpt-5-mini",
        OPENAI_FALLBACK_MODEL="openai:gpt-4.1-mini",
    )
    assert (
        _chat_model(settings, settings.OPENAI_FAST_MODEL, "minimal").reasoning_effort == "minimal"
    )
    # Non-reasoning models reject the parameter, so it is never sent to them.
    assert _chat_model(settings, settings.OPENAI_FALLBACK_MODEL, "low").reasoning_effort is None

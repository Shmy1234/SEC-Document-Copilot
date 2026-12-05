import pytest
from langchain_core.runnables.fallbacks import RunnableWithFallbacks

from app.assistant.models import build_chat_models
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

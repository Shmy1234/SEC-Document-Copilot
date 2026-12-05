import asyncio

import httpx
import openai
import pytest
from langchain_core.runnables import RunnableLambda

from app.llm.resilience import (
    CircuitBreaker,
    CircuitBreakerRunnable,
    CircuitOpenError,
    CircuitState,
    resilient,
)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _timeout() -> openai.APITimeoutError:
    return openai.APITimeoutError(request=httpx.Request("POST", "https://api.openai.com"))


def _flaky(failures: int, error_factory=_timeout):
    calls = {"n": 0}

    async def run(value):
        calls["n"] += 1
        if calls["n"] <= failures:
            raise error_factory()
        return f"primary:{value}"

    return RunnableLambda(lambda v: v, afunc=run), calls


def test_breaker_opens_after_threshold_and_half_opens_after_cooldown() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker("m", failure_threshold=2, recovery_seconds=10, clock=clock)
    breaker.record_failure()
    assert breaker.state is CircuitState.CLOSED
    breaker.record_failure()
    assert breaker.state is CircuitState.OPEN and not breaker.allow()

    clock.now = 10
    assert breaker.state is CircuitState.HALF_OPEN
    assert breaker.allow()  # one trial
    assert not breaker.allow()  # no concurrent second trial
    breaker.record_success()
    assert breaker.state is CircuitState.CLOSED


def test_failed_half_open_trial_reopens_immediately() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker("m", failure_threshold=3, recovery_seconds=5, clock=clock)
    for _ in range(3):
        breaker.record_failure()
    clock.now = 5
    assert breaker.allow()
    breaker.record_failure()
    assert breaker.state is CircuitState.OPEN


def test_open_circuit_fails_fast_without_calling_the_model() -> None:
    model, calls = _flaky(failures=100)
    breaker = CircuitBreaker("m", failure_threshold=2)
    guarded = CircuitBreakerRunnable(model, breaker)
    for _ in range(2):
        with pytest.raises(openai.APITimeoutError):
            asyncio.run(guarded.ainvoke("q"))
    with pytest.raises(CircuitOpenError):
        asyncio.run(guarded.ainvoke("q"))
    assert calls["n"] == 2


def test_validation_errors_do_not_trip_the_breaker() -> None:
    model, _ = _flaky(failures=100, error_factory=lambda: ValueError("bad output"))
    breaker = CircuitBreaker("m", failure_threshold=1)
    with pytest.raises(ValueError):
        asyncio.run(CircuitBreakerRunnable(model, breaker).ainvoke("q"))
    assert breaker.state is CircuitState.CLOSED


def test_falls_back_on_transient_error_and_on_open_circuit() -> None:
    model, calls = _flaky(failures=100)
    fallback = RunnableLambda(lambda v: f"fallback:{v}")
    chain = resilient(model, fallback, breaker=CircuitBreaker("m", failure_threshold=1))
    assert asyncio.run(chain.ainvoke("q")) == "fallback:q"  # timeout -> fallback
    assert asyncio.run(chain.ainvoke("q")) == "fallback:q"  # open -> fallback, no call
    assert calls["n"] == 1


def test_fallback_is_not_used_for_non_transient_errors() -> None:
    model, _ = _flaky(failures=1, error_factory=lambda: ValueError("schema"))
    chain = resilient(model, RunnableLambda(lambda v: "fallback"), breaker=CircuitBreaker("m"))
    with pytest.raises(ValueError):
        asyncio.run(chain.ainvoke("q"))


def test_sync_invoke_is_guarded_too() -> None:
    breaker = CircuitBreaker("m", failure_threshold=1)

    def boom(_):
        raise _timeout()

    with pytest.raises(openai.APITimeoutError):
        CircuitBreakerRunnable(RunnableLambda(boom), breaker).invoke("q")
    assert breaker.state is CircuitState.OPEN


def test_threshold_must_be_positive() -> None:
    with pytest.raises(ValueError):
        CircuitBreaker("m", failure_threshold=0)

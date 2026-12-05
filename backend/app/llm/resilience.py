"""What happens when a model fails.

Three layers, cheapest first:

1. Client retries. The OpenAI client retries 429/5xx with backoff and honours
   Retry-After (ChatOpenAI max_retries).
2. Circuit breaker per model. After N consecutive transient failures the circuit
   opens and calls fail fast for a cool-down, instead of every request waiting
   out the same timeouts. One trial call (half-open) decides whether it closes.
3. Fallback model. Transient errors and an open circuit hand the request to a
   secondary model, so an outage on one model degrades quality, not availability.

Validation errors are not transient: they mean the model answered badly, so they
pass through untouched and never trip the breaker.
"""

import asyncio
from collections.abc import Callable
from enum import Enum
from time import monotonic
from typing import Any, TypeVar

import openai
import structlog
from langchain_core.runnables import Runnable, RunnableConfig

logger = structlog.get_logger(__name__)

Input = TypeVar("Input")
Output = TypeVar("Output")

TRANSIENT_ERRORS: tuple[type[BaseException], ...] = (
    openai.RateLimitError,
    openai.APITimeoutError,
    openai.APIConnectionError,
    openai.InternalServerError,
    asyncio.TimeoutError,
)


class CircuitOpenError(RuntimeError):
    """The model's circuit is open; the call was not attempted."""


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(
        self,
        name: str,
        *,
        failure_threshold: int = 5,
        recovery_seconds: float = 30.0,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be at least 1")
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_seconds = recovery_seconds
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None
        self._trial_in_flight = False

    @property
    def state(self) -> CircuitState:
        if self._opened_at is None:
            return CircuitState.CLOSED
        if self._clock() - self._opened_at >= self.recovery_seconds:
            return CircuitState.HALF_OPEN
        return CircuitState.OPEN

    def allow(self) -> bool:
        state = self.state
        if state is CircuitState.CLOSED:
            return True
        if state is CircuitState.HALF_OPEN and not self._trial_in_flight:
            self._trial_in_flight = True
            return True
        return False

    def record_success(self) -> None:
        if self._opened_at is not None:
            logger.info("circuit_closed", model=self.name)
        self._failures = 0
        self._opened_at = None
        self._trial_in_flight = False

    def release_trial(self) -> None:
        self._trial_in_flight = False

    def record_failure(self) -> None:
        self._failures += 1
        trial_failed = self._trial_in_flight
        self._trial_in_flight = False
        if trial_failed or self._failures >= self.failure_threshold:
            self._opened_at = self._clock()
            logger.warning("circuit_opened", model=self.name, failures=self._failures)


class CircuitBreakerRunnable(Runnable[Input, Output]):
    """Wraps a runnable so its transient failures feed a CircuitBreaker."""

    def __init__(self, bound: Runnable[Input, Output], breaker: CircuitBreaker) -> None:
        self.bound = bound
        self.breaker = breaker

    def _check(self) -> None:
        if not self.breaker.allow():
            raise CircuitOpenError(f"circuit open for {self.breaker.name}")

    def invoke(self, input: Input, config: RunnableConfig | None = None, **kwargs: Any) -> Output:
        self._check()
        try:
            output = self.bound.invoke(input, config, **kwargs)
        except TRANSIENT_ERRORS:
            self.breaker.record_failure()
            raise
        except BaseException:
            # Not the provider's fault: free a half-open trial without a verdict.
            self.breaker.release_trial()
            raise
        self.breaker.record_success()
        return output

    async def ainvoke(
        self, input: Input, config: RunnableConfig | None = None, **kwargs: Any
    ) -> Output:
        self._check()
        try:
            output = await self.bound.ainvoke(input, config, **kwargs)
        except TRANSIENT_ERRORS:
            self.breaker.record_failure()
            raise
        except BaseException:
            self.breaker.release_trial()
            raise
        self.breaker.record_success()
        return output


def resilient[Input, Output](
    primary: Runnable[Input, Output],
    fallback: Runnable[Input, Output] | None,
    *,
    breaker: CircuitBreaker,
) -> Runnable[Input, Output]:
    """Primary behind a circuit breaker, falling back on transient failure."""
    guarded = CircuitBreakerRunnable(primary, breaker)
    if fallback is None:
        return guarded
    return guarded.with_fallbacks(
        [fallback],
        exceptions_to_handle=(*TRANSIENT_ERRORS, CircuitOpenError),
    )

import pytest

from app.llmops.rate_limit import ConcurrencyLimiter, TokenBucketLimiter


class Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


def test_burst_then_refill_at_the_configured_rate() -> None:
    clock = Clock()
    limiter = TokenBucketLimiter(per_minute=6, burst=2, clock=clock)  # one token per 10 s
    assert limiter.acquire("u") == 0
    assert limiter.acquire("u") == 0
    assert limiter.acquire("u") == 10
    clock.now = 10
    assert limiter.acquire("u") == 0
    assert limiter.acquire("u") > 0


def test_users_have_independent_buckets() -> None:
    limiter = TokenBucketLimiter(per_minute=1, burst=1, clock=Clock())
    assert limiter.acquire("a") == 0
    assert limiter.acquire("a") > 0
    assert limiter.acquire("b") == 0


def test_tracked_keys_are_bounded() -> None:
    limiter = TokenBucketLimiter(per_minute=1, burst=1, max_keys=2, clock=Clock())
    for key in "abc":
        limiter.acquire(key)
    assert list(limiter._buckets) == ["b", "c"]


def test_refill_never_exceeds_burst() -> None:
    clock = Clock()
    limiter = TokenBucketLimiter(per_minute=60, burst=2, clock=clock)
    clock.now = 3600
    assert [limiter.acquire("u") for _ in range(3)][:2] == [0, 0]
    assert limiter.acquire("u") > 0


def test_concurrency_limiter_sheds_past_capacity() -> None:
    limiter = ConcurrencyLimiter(2)
    assert limiter.try_acquire() and limiter.try_acquire()
    assert not limiter.try_acquire()
    limiter.release()
    assert limiter.try_acquire()


@pytest.mark.parametrize("kwargs", [{"per_minute": 0, "burst": 1}, {"per_minute": 1, "burst": 0}])
def test_invalid_limits_are_rejected(kwargs) -> None:
    with pytest.raises(ValueError):
        TokenBucketLimiter(**kwargs)

"""Tests de resiliencia - Expediente 72."""
import time
import pytest
from opc_agents.resilience.circuit_breaker import CircuitBreaker, CircuitBreakerError, CircuitState
from opc_agents.resilience.idempotency import idempotent, _idempotency_store
from opc_agents.resilience.retry import retry_with_backoff
from opc_agents.resilience.rate_limiter import RateLimiter, RateLimitConfig


class TestCircuitBreaker:
    def test_initial_closed(self):
        cb = CircuitBreaker(failure_threshold=3)
        assert cb.state == CircuitState.CLOSED

    def test_opens_after_failures(self):
        cb = CircuitBreaker(failure_threshold=3)
        def fail(): raise ValueError('x')
        w = cb(fail)
        for _ in range(3):
            with pytest.raises(ValueError): w()
        assert cb.state == CircuitState.OPEN

    def test_raises_when_open(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=60)
        def fail(): raise ValueError('x')
        w = cb(fail)
        with pytest.raises(ValueError): w()
        with pytest.raises(CircuitBreakerError): w()

    def test_recovers_after_timeout(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0)
        n = [0]
        def flaky():
            n[0] += 1
            if n[0] == 1: raise ValueError('x')
            return 'ok'
        w = cb(flaky)
        with pytest.raises(ValueError): w()
        time.sleep(0.1)
        assert w() == 'ok'
        assert cb.state == CircuitState.CLOSED


class TestIdempotency:
    def setup_method(self):
        _idempotency_store.clear()

    def test_first_call_executes(self):
        n = [0]
        @idempotent(ttl_seconds=60)
        def fn(x):
            n[0] += 1
            return x * 2
        assert fn(5) == 10
        assert n[0] == 1

    def test_second_call_cached(self):
        n = [0]
        @idempotent(ttl_seconds=60)
        def fn(x):
            n[0] += 1
            return x * 2
        fn(5); fn(5)
        assert n[0] == 1

    def test_different_args_execute(self):
        n = [0]
        @idempotent(ttl_seconds=60)
        def fn(x):
            n[0] += 1
            return x * 2
        fn(5); fn(6)
        assert n[0] == 2


class TestRetry:
    def test_succeeds_first_try(self):
        @retry_with_backoff(max_retries=3, base_delay=0.01)
        def fn(): return 'ok'
        assert fn() == 'ok'

    def test_retries_then_succeeds(self):
        n = [0]
        @retry_with_backoff(max_retries=3, base_delay=0.01, jitter=False)
        def fn():
            n[0] += 1
            if n[0] < 3: raise ValueError('t')
            return 'ok'
        assert fn() == 'ok'
        assert n[0] == 3

    def test_raises_after_max(self):
        @retry_with_backoff(max_retries=2, base_delay=0.01, jitter=False)
        def fn(): raise ValueError('p')
        with pytest.raises(ValueError): fn()


class TestRateLimiter:
    def test_allows_within_limit(self):
        rl = RateLimiter()
        rl.add_bucket('t', RateLimitConfig(max_tokens=3, refill_rate=1.0))
        assert rl.allow('t') and rl.allow('t') and rl.allow('t')
        assert not rl.allow('t')

    def test_refills(self):
        rl = RateLimiter()
        rl.add_bucket('t', RateLimitConfig(max_tokens=1, refill_rate=100.0))
        assert rl.allow('t')
        assert not rl.allow('t')
        time.sleep(0.05)
        assert rl.allow('t')

    def test_unconfigured_allowed(self):
        rl = RateLimiter()
        assert rl.allow('unknown')

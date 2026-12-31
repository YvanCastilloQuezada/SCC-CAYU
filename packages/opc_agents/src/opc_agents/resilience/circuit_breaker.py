from enum import Enum
from datetime import datetime, timedelta
from typing import Callable, Any

class CircuitState(Enum):
    CLOSED = "closed"; OPEN = "open"; HALF_OPEN = "half_open"

class CircuitBreakerError(Exception): pass

class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout: int = 60, expected_exceptions: tuple = (Exception,)):
        if failure_threshold < 1: raise ValueError("failure_threshold must be >= 1")
        if recovery_timeout < 0: raise ValueError("recovery_timeout must be >= 0")
        self.failure_threshold, self.recovery_timeout, self.expected_exceptions = failure_threshold, recovery_timeout, expected_exceptions
        self.state, self.failure_count, self.last_failure_time = CircuitState.CLOSED, 0, None

    def __call__(self, func: Callable) -> Callable:
        def wrapper(*args, **kwargs): return self.call(func, *args, **kwargs)
        return wrapper

    def call(self, func: Callable, *args, **kwargs) -> Any:
        if self.state == CircuitState.OPEN:
            if self.last_failure_time and (datetime.now() - self.last_failure_time) > timedelta(seconds=self.recovery_timeout):
                self.state = CircuitState.HALF_OPEN
            else:
                raise CircuitBreakerError(f"Circuit OPEN. Last failure: {self.last_failure_time}")
        try:
            result = func(*args, **kwargs)
            self.failure_count = 0
            if self.state == CircuitState.HALF_OPEN: self.state = CircuitState.CLOSED
            return result
        except self.expected_exceptions as e:
            self.failure_count += 1
            self.last_failure_time = datetime.now()
            if self.failure_count >= self.failure_threshold: self.state = CircuitState.OPEN
            raise

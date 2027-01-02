import time
import random
from typing import Any
from collections.abc import Callable
from functools import wraps

def retry_with_backoff(max_retries: int = 3, base_delay: float = 1.0, max_delay: float = 30.0, exponential_base: float = 2.0, jitter: bool = True, expected_exceptions: tuple[type[Exception], ...] = (Exception,)):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            for attempt in range(max_retries + 1):
                try: return func(*args, **kwargs)
                except expected_exceptions as e:
                    last_exception = e
                    if attempt == max_retries: raise
                    delay = min(base_delay * (exponential_base ** attempt), max_delay)
                    if jitter: delay = delay * (0.5 + random.random())
                    time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator

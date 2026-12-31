from typing import Any
import hashlib
import json
from datetime import datetime, timedelta
from collections.abc import Callable
from functools import wraps

_idempotency_store: dict[str, Any] = {}

def idempotent(ttl_seconds: int = 3600):
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            key = hashlib.sha256(f"{func.__name__}:{json.dumps(args, sort_keys=True, default=str)}:{json.dumps(kwargs, sort_keys=True, default=str)}".encode()).hexdigest()
            if key in _idempotency_store and datetime.now() < _idempotency_store[key]['expires_at']:
                return _idempotency_store[key]['result']
            result = func(*args, **kwargs)
            _idempotency_store[key] = {'result': result, 'expires_at': datetime.now() + timedelta(seconds=ttl_seconds)}
            return result
        return wrapper
    return decorator

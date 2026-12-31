import time
from typing import Dict
from dataclasses import dataclass

@dataclass
class RateLimitConfig:
    max_tokens: int
    refill_rate: float

class TokenBucket:
    def __init__(self, config: RateLimitConfig):
        self.config, self.tokens, self.last_refill = config, float(config.max_tokens), time.time()
    def _refill(self):
        now = time.time()
        self.tokens = min(self.config.max_tokens, self.tokens + ((now - self.last_refill) * self.config.refill_rate))
        self.last_refill = now
    def consume(self, tokens: int = 1) -> bool:
        self._refill()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False

class RateLimiter:
    def __init__(self): self.buckets: Dict[str, TokenBucket] = {}
    def add_bucket(self, key: str, config: RateLimitConfig): self.buckets[key] = TokenBucket(config)
    def allow(self, key: str, tokens: int = 1) -> bool:
        return self.buckets[key].consume(tokens) if key in self.buckets else True

api_rate_limiter = RateLimiter()
api_rate_limiter.add_bucket("intake_analyze", RateLimitConfig(max_tokens=50, refill_rate=5.0))
api_rate_limiter.add_bucket("resolve", RateLimitConfig(max_tokens=100, refill_rate=10.0))

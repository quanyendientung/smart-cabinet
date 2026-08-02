"""
Rate Limiter Module

Provides Redis-backed rate limiting for API endpoints.
Supports sliding window, token bucket, and fixed window algorithms.
"""

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any

from redis.asyncio import Redis


class RateLimitAlgorithm(Enum):
    """Rate limiting algorithm types."""

    FIXED_WINDOW = "fixed_window"
    SLIDING_WINDOW = "sliding_window"
    TOKEN_BUCKET = "token_bucket"


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""

    requests: int = 1000
    window_seconds: int = 60
    algorithm: RateLimitAlgorithm = RateLimitAlgorithm.SLIDING_WINDOW
    burst_size: Optional[int] = None
    key_prefix: str = "ratelimit"

    def __post_init__(self):
        if self.burst_size is None:
            self.burst_size = self.requests


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""

    allowed: bool
    limit: int
    remaining: int
    reset_at: int
    retry_after: Optional[int] = None


class RateLimiter:
    """
    Redis-backed rate limiter supporting multiple algorithms.
    
    Usage:
        limiter = RateLimiter(redis_client)
        result = await limiter.check("user:123", RateLimitConfig(requests=100))
        if not result.allowed:
            raise RateLimitExceeded(result.retry_after)
    """

    def __init__(
        self,
        redis: Redis,
        default_config: Optional[RateLimitConfig] = None,
    ):
        self.redis = redis
        self.default_config = default_config or RateLimitConfig()

    async def check(
        self,
        key: str,
        config: Optional[RateLimitConfig] = None,
        user_identifier: Optional[str] = None,
    ) -> RateLimitResult:
        """
        Check if request is allowed under rate limits.
        
        Args:
            key: Unique identifier for the rate limit scope
            config: Rate limit configuration (uses default if not provided)
            user_identifier: Additional user-specific identifier
            
        Returns:
            RateLimitResult with allowed status and metadata
        """
        config = config or self.default_config
        full_key = f"{config.key_prefix}:{key}"

        if user_identifier:
            full_key = f"{full_key}:{user_identifier}"

        if config.algorithm == RateLimitAlgorithm.SLIDING_WINDOW:
            return await self._sliding_window(full_key, config)
        elif config.algorithm == RateLimitAlgorithm.TOKEN_BUCKET:
            return await self._token_bucket(full_key, config)
        else:
            return await self._fixed_window(full_key, config)

    async def _fixed_window(
        self,
        key: str,
        config: RateLimitConfig,
    ) -> RateLimitResult:
        """Fixed window algorithm - simple but may have boundary spikes."""
        now = int(time.time())
        window_start = now - (now % config.window_seconds)
        window_key = f"{key}:{window_start}"

        current = await self.redis.incr(window_key)
        if current == 1:
            await self.redis.expire(window_key, config.window_seconds * 2)

        allowed = current <= config.requests
        remaining = max(0, config.requests - current)
        reset_at = window_start + config.window_seconds
        retry_after = None if allowed else reset_at - now

        return RateLimitResult(
            allowed=allowed,
            limit=config.requests,
            remaining=remaining,
            reset_at=reset_at,
            retry_after=retry_after,
        )

    async def _sliding_window(
        self,
        key: str,
        config: RateLimitConfig,
    ) -> RateLimitResult:
        """
        Sliding window algorithm - smoother rate limiting.
        
        Uses Redis sorted sets for accurate rate limiting across window boundaries.
        """
        now = int(time.time())
        window_start = now - config.window_seconds

        pipe = self.redis.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zcard(key)
        pipe.zadd(key, {str(now): now})
        pipe.expire(key, config.window_seconds)
        results = await pipe.execute()

        current_count = results[1]
        allowed = current_count < config.requests
        remaining = max(0, config.requests - current_count - 1)
        reset_at = now + config.window_seconds
        retry_after = None if allowed else config.window_seconds

        return RateLimitResult(
            allowed=allowed,
            limit=config.requests,
            remaining=remaining,
            reset_at=reset_at,
            retry_after=retry_after,
        )

    async def _token_bucket(
        self,
        key: str,
        config: RateLimitConfig,
    ) -> RateLimitResult:
        """
        Token bucket algorithm - allows burst traffic.
        
        Tokens refill at a constant rate, with a maximum bucket size.
        """
        now = time.time()
        bucket_key = f"{key}:bucket"
        
        data = await self.redis.hgetall(bucket_key)
        
        if not data:
            tokens = config.burst_size
            last_refill = now
        else:
            tokens = float(data.get(b"tokens", config.burst_size))
            last_refill = float(data.get(b"last_refill", now))
        
        elapsed = now - last_refill
        refill_rate = config.requests / config.window_seconds
        tokens = min(config.burst_size, tokens + elapsed * refill_rate)
        
        allowed = tokens >= 1
        if allowed:
            tokens -= 1
        
        await self.redis.hset(
            bucket_key,
            mapping={
                "tokens": str(tokens),
                "last_refill": str(now),
            },
        )
        await self.redis.expire(bucket_key, config.window_seconds * 2)
        
        remaining = int(max(0, tokens))
        reset_at = int(now + ((1 - tokens) / refill_rate) if tokens < 1 else now + config.window_seconds)
        retry_after = None if allowed else 1

        return RateLimitResult(
            allowed=allowed,
            limit=config.burst_size,
            remaining=remaining,
            reset_at=reset_at,
            retry_after=retry_after,
        )

    async def reset(self, key: str) -> None:
        """Reset rate limit for a key."""
        pattern = f"{self.default_config.key_prefix}:{key}:*"
        async for match_key in self.redis.scan_iter(match=pattern):
            await self.redis.delete(match_key)

    async def get_status(
        self,
        key: str,
        config: Optional[RateLimitConfig] = None,
    ) -> Dict[str, Any]:
        """Get current rate limit status without incrementing."""
        config = config or self.default_config
        full_key = f"{config.key_prefix}:{key}"

        if config.algorithm == RateLimitAlgorithm.SLIDING_WINDOW:
            now = int(time.time())
            window_start = now - config.window_seconds
            await self.redis.zremrangebyscore(full_key, 0, window_start)
            current = await self.redis.zcard(full_key)
        else:
            now = int(time.time())
            window_start = now - (now % config.window_seconds)
            window_key = f"{full_key}:{window_start}"
            current = int(await self.redis.get(window_key) or 0)

        return {
            "key": key,
            "limit": config.requests,
            "remaining": max(0, config.requests - current),
            "reset_at": window_start + config.window_seconds,
        }


class RateLimitExceeded(Exception):
    """Exception raised when rate limit is exceeded."""

    def __init__(self, retry_after: Optional[int] = None):
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded. Retry after {retry_after} seconds.")


class RateLimitMiddleware:
    """
    FastAPI middleware for rate limiting.
    
    Usage:
        app.add_middleware(
            RateLimitMiddleware,
            redis=redis_client,
            config=RateLimitConfig(requests=100, window_seconds=60)
        )
    """

    def __init__(
        self,
        app,
        redis: Redis,
        config: Optional[RateLimitConfig] = None,
        key_func: Optional[callable] = None,
    ):
        self.app = app
        self.redis = redis
        self.config = config or RateLimitConfig()
        self.key_func = key_func or self._default_key_func
        self.limiter = RateLimiter(redis, self.config)

    def _default_key_func(self, request) -> str:
        """Default key function using client IP."""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = scope
        key = self.key_func(request)
        
        result = await self.limiter.check(key)

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"X-RateLimit-Limit", str(result.limit).encode()))
                headers.append((b"X-RateLimit-Remaining", str(result.remaining).encode()))
                headers.append((b"X-RateLimit-Reset", str(result.reset_at).encode()))
                if result.retry_after:
                    headers.append((b"Retry-After", str(result.retry_after).encode()))
                message["headers"] = headers
            await send(message)

        if not result.allowed:
            response_body = b'{"error": "Rate limit exceeded"}'
            await send({
                "type": "http.response.start",
                "status": 429,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"retry-after", str(result.retry_after or 60).encode()),
                ],
            })
            await send({
                "type": "http.response.body",
                "body": response_body,
            })
            return

        await self.app(scope, receive, send_wrapper)

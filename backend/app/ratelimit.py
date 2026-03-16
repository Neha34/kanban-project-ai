import time
from collections import defaultdict


class RateLimiter:
    """Sliding-window rate limiter keyed by an arbitrary string (IP, user_id, etc.)."""

    def __init__(self, max_calls: int, window_seconds: int):
        self._max_calls = max_calls
        self._window = window_seconds
        self._log: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window
        calls = [t for t in self._log[key] if t > cutoff]
        self._log[key] = calls
        if len(calls) >= self._max_calls:
            return False
        self._log[key].append(now)
        return True

    def clear(self) -> None:
        self._log.clear()


# 10 login attempts per minute per IP
login_limiter = RateLimiter(max_calls=10, window_seconds=60)

# 20 AI chat requests per minute per user
ai_chat_limiter = RateLimiter(max_calls=20, window_seconds=60)

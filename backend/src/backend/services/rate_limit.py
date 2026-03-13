from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock


class RateLimitExceededError(RuntimeError):
    pass


class SimpleRateLimiter:
    def __init__(self, *, limit: int, window_seconds: int = 60) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[tuple[str, str], list[float]] = defaultdict(list)
        self._lock = Lock()

    def check(self, bucket: str, key: str) -> None:
        now = time.time()
        with self._lock:
            timestamps = [
                timestamp
                for timestamp in self._events[(bucket, key)]
                if now - timestamp < self.window_seconds
            ]
            if len(timestamps) >= self.limit:
                raise RateLimitExceededError("Too many write requests. Please retry shortly.")
            timestamps.append(now)
            self._events[(bucket, key)] = timestamps

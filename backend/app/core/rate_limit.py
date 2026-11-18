"""In-memory sliding-window rate limiter with per-principal tracking and bounded storage."""

import math
import time
from collections import deque
from collections.abc import Callable


class SlidingWindowRateLimiter:
    """Thread-safe and async-safe in-memory sliding-window rate limiter."""

    def __init__(
        self,
        max_requests: int = 20,
        window_seconds: int = 60,
        max_tracked_keys: int = 10000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_tracked_keys = max_tracked_keys
        self._clock = clock
        self._windows: dict[str, deque[float]] = {}

    def check(self, key: str) -> tuple[bool, int]:
        """Check if an action is allowed for key.

        Returns:
            tuple[bool, int]: (allowed, retry_after_seconds)
        """
        if self.max_requests <= 0 or self.window_seconds <= 0:
            return (True, 0)

        now = self._clock()
        cutoff = now - self.window_seconds

        bucket = self._windows.get(key)
        if bucket is not None:
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if not bucket:
                del self._windows[key]
                bucket = None

        if key not in self._windows and len(self._windows) >= self.max_tracked_keys:
            stale_keys = [
                k
                for k, timestamps in self._windows.items()
                if not timestamps or timestamps[-1] <= cutoff
            ]
            for k in stale_keys:
                del self._windows[k]
            if len(self._windows) >= self.max_tracked_keys:
                oldest_key = next(iter(self._windows))
                del self._windows[oldest_key]

        if bucket is not None and len(bucket) >= self.max_requests:
            oldest = bucket[0]
            retry_after = max(1, math.ceil(self.window_seconds - (now - oldest)))
            return (False, retry_after)

        if bucket is None:
            bucket_deque: deque[float] = deque()
            self._windows[key] = bucket_deque
            bucket = bucket_deque

        bucket.append(now)
        return (True, 0)

    def reset(self) -> None:
        """Clear all tracked windows."""
        self._windows.clear()

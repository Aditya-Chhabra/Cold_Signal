import time
from collections import deque


class RateLimitTracker:
    """
    Tracks request counts per provider using a sliding time window.
    Used to proactively skip providers that have exhausted their free-tier budget
    before making an API call.
    """

    def __init__(self) -> None:
        self._minute: dict[str, deque] = {}
        self._day: dict[str, deque] = {}

    def record(self, name: str) -> None:
        """Record one request for this provider (call on every attempt, success or 429)."""
        now = time.time()
        self._minute.setdefault(name, deque()).append(now)
        self._day.setdefault(name, deque()).append(now)

    def can_use(self, name: str, rpm_limit: int, rpd_limit: int) -> bool:
        """Return True if this provider still has budget for another request."""
        now = time.time()

        minute_q = self._minute.setdefault(name, deque())
        while minute_q and minute_q[0] < now - 60:
            minute_q.popleft()

        day_q = self._day.setdefault(name, deque())
        while day_q and day_q[0] < now - 86400:
            day_q.popleft()

        return len(minute_q) < rpm_limit and len(day_q) < rpd_limit

    def remaining_rpd(self, name: str, rpd_limit: int) -> int:
        """Return remaining daily requests for this provider."""
        now = time.time()
        day_q = self._day.get(name, deque())
        used = sum(1 for t in day_q if t >= now - 86400)
        return max(0, rpd_limit - used)

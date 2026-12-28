from collections import defaultdict, deque
from collections.abc import Callable, Hashable


class Limiter:
    """At most `limit` requests of each user in any stretch of `seconds` seconds."""

    def __init__(self, limit: int, seconds: float, clock: Callable[[], float]):
        """clock() gives the time in seconds."""
        self.limit, self.seconds, self.clock = limit, seconds, clock
        self.times: dict[Hashable, deque[float]] = defaultdict(
            deque
        )  # of the allowed requests, the oldest first

    def allow(self, user: Hashable) -> bool:
        """Whether this user may make a request now. If so, it counts."""
        now, times = self.clock(), self.times[user]
        while times and times[0] + self.seconds <= now:
            times.popleft()
        if len(times) >= self.limit:
            return False
        times.append(now)
        return True

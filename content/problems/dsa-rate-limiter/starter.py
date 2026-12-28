from collections.abc import Callable, Hashable


class Limiter:
    """At most `limit` requests of each user in any stretch of `seconds` seconds."""

    def __init__(self, limit: int, seconds: float, clock: Callable[[], float]):
        """clock() gives the time in seconds."""
        ...

    def allow(self, user: Hashable) -> bool:
        """Whether this user may make a request now. If so, it counts."""
        ...

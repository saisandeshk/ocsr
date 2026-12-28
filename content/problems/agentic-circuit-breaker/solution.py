import math
from collections.abc import Callable


class Breaker:
    """Stands in front of a service and stops asking when it is down."""

    def __init__(self, limit: int, pause: float, clock: Callable[[], float]):
        """After `limit` failures in a row, calls are refused for `pause` seconds.

        clock() gives the time.
        """
        self.limit, self.pause, self.clock = limit, pause, clock
        self.failures = 0  # in a row
        self.refuse_until = -math.inf

    def call(self, work: Callable[[], object]) -> object:
        """The result or the error of work().

        Raises Refused, without calling it, if the service seems to be down.
        """
        if self.clock() < self.refuse_until:
            raise Refused
        if self.failures >= self.limit:
            self.refuse_until = (
                math.inf
            )  # this call is the trial, and nobody else gets through until it is over
        try:
            result = work()
        except Exception:
            self.failures += 1
            if self.failures >= self.limit:
                self.refuse_until = self.clock() + self.pause
            raise
        self.failures = 0
        self.refuse_until = -math.inf
        return result


# Ready to use:


class Refused(Exception):
    """The service was not asked."""

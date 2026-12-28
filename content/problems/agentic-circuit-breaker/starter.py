from collections.abc import Callable


class Breaker:
    """Stands in front of a service and stops asking when it is down."""

    def __init__(self, limit: int, pause: float, clock: Callable[[], float]):
        """After `limit` failures in a row, calls are refused for `pause` seconds.

        clock() gives the time.
        """
        ...

    def call(self, work: Callable[[], object]) -> object:
        """The result or the error of work().

        Raises Refused, without calling it, if the service seems to be down.
        """
        ...


# Ready to use:


class Refused(Exception):
    """The service was not asked."""

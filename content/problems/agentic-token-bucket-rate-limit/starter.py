from collections.abc import Callable


class Bucket:
    """Tokens come in at a steady rate, and requests take them out."""

    def __init__(self, rate: float, burst: float, clock: Callable[[], float]):
        """A full bucket for at most `burst` tokens,
        into which `rate` of them drop per second. clock() gives the time."""
        ...

    def take(self, cost: float = 1) -> float:
        """Takes the tokens and returns 0.0, or takes nothing and returns how many
        seconds are missing."""
        ...

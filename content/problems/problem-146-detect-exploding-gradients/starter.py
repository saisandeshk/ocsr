import math


class NormGuard:
    """Says which steps to skip because their gradient is unusually
    long for this run."""

    def __init__(self, rate: float = 0.05, limit: float = 4.0, warmup: int = 20):
        ...

    def check(self, norm: float) -> bool:
        """True if the step should be skipped.

        A normal norm is learned, and an unusual one is not.
        """
        ...

import math


class NormGuard:
    """Says which steps to skip because their gradient is unusually
    long for this run."""

    def __init__(self, rate: float = 0.05, limit: float = 4.0, warmup: int = 20):
        self.rate, self.limit, self.warmup = rate, limit, warmup
        self.mean = self.variance = 0.0
        self.seen = 0

    def check(self, norm: float) -> bool:
        """True if the step should be skipped.

        A normal norm is learned, and an unusual one is not.
        """
        if not math.isfinite(norm):
            return True
        if norm == 0:
            return False
        x = math.log(norm)
        if self.seen >= self.warmup and x > self.mean + self.limit * math.sqrt(
            self.variance
        ):
            return True
        if self.seen == 0:
            self.mean = x
        else:
            delta = x - self.mean
            self.mean += self.rate * delta
            self.variance = (1 - self.rate) * (self.variance + self.rate * delta**2)
        self.seen += 1
        return False

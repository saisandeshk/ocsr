from collections.abc import Callable


class Bucket:
    """Tokens come in at a steady rate, and requests take them out."""

    def __init__(self, rate: float, burst: float, clock: Callable[[], float]):
        """A full bucket for at most `burst` tokens,
        into which `rate` of them drop per second. clock() gives the time."""
        self.rate, self.burst, self.clock = rate, burst, clock
        self.tokens, self.at = burst, clock()  # so many tokens at that time

    def take(self, cost: float = 1) -> float:
        """Takes the tokens and returns 0.0, or takes nothing and returns how many
        seconds are missing."""
        if cost > self.burst:
            raise ValueError(f"the bucket never holds {cost} tokens")
        now = self.clock()
        self.tokens = min(self.burst, self.tokens + self.rate * (now - self.at))
        self.at = now
        if self.tokens < cost:
            return (cost - self.tokens) / self.rate
        self.tokens -= cost
        return 0.0

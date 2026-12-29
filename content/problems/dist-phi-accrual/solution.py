import math
from collections import deque
from statistics import NormalDist, fmean, pstdev


class Detector:
    """Says how unusual the silence of a server is, compared with its past."""

    def __init__(self, size: int = 100, least: float = 0.05):
        self.gaps = deque(maxlen=size)
        self.least = least
        self.last = None

    def beat(self, now: float) -> None:
        """Notes a sign of life."""
        if self.last is not None:
            self.gaps.append(now - self.last)
        self.last = now

    def phi(self, now: float) -> float:
        """The level of suspicion at this time."""
        if not self.gaps:
            return 0.0
        mean, spread = self._usual()
        chance = math.erfc((now - self.last - mean) / (spread * math.sqrt(2))) / 2
        return -math.log10(chance) if chance else math.inf

    def patience(self, level: float) -> float:
        """How many seconds after the last sign of life the level is reached."""
        if not self.gaps:
            return math.inf
        mean, spread = self._usual()
        return mean - spread * NormalDist().inv_cdf(10**-level)

    def _usual(self):
        """The mean and the standard deviation of the last gaps."""
        return fmean(self.gaps), max(pstdev(self.gaps), self.least)

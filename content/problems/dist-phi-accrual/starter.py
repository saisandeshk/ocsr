import math
from collections import deque
from statistics import NormalDist, fmean, pstdev


class Detector:
    """Says how unusual the silence of a server is, compared with its past."""

    def __init__(self, size: int = 100, least: float = 0.05):
        ...

    def beat(self, now: float) -> None:
        """Notes a sign of life."""
        ...

    def phi(self, now: float) -> float:
        """The level of suspicion at this time."""
        ...

    def patience(self, level: float) -> float:
        """How many seconds after the last sign of life the level is reached."""
        ...

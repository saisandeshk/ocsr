from itertools import combinations
from math import cos, dist, pi, sin, sqrt


def seed(k: int, turn: float) -> tuple[float, float]:
    """Where seed k lies, if each seed is turned by this part of a full turn."""
    ...


def closest(n: int, turn: float) -> float:
    """The smallest distance between two of the seeds 1 to n."""
    ...


def arms(k: int, turn: float) -> tuple[int, int]:
    """How many numbers before k its two closest older neighbors are."""
    ...

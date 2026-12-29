from itertools import combinations
from math import cos, dist, pi, sin, sqrt


def seed(k: int, turn: float) -> tuple[float, float]:
    """Where seed k lies, if each seed is turned by this part of a full turn."""
    r, direction = sqrt(k), 2 * pi * k * turn
    return r * cos(direction), r * sin(direction)


def closest(n: int, turn: float) -> float:
    """The smallest distance between two of the seeds 1 to n."""
    seeds = [seed(k, turn) for k in range(1, n + 1)]
    return min(dist(p, q) for p, q in combinations(seeds, 2))


def arms(k: int, turn: float) -> tuple[int, int]:
    """How many numbers before k its two closest older neighbors are."""
    here = seed(k, turn)
    near = sorted(range(1, k), key=lambda j: dist(here, seed(j, turn)))
    return k - max(near[:2]), k - min(near[:2])

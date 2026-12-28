import math
from statistics import NormalDist

NORMAL = NormalDist()


def visitors_needed(
    p0: float, p1: float, alpha: float = 0.05, power: float = 0.8
) -> int:
    """How many visitors each of the two groups needs to find a change of the rate
    from p0 to p1."""
    ...


def power_of(n: int, p0: float, p1: float, alpha: float = 0.05) -> float:
    """How often a test with n visitors in each group finds a change of the rate
    from p0 to p1."""
    ...

import math


def success_rate(successes: int, n: int) -> float:
    """The share of runs that succeeded, 0 without any runs."""
    return successes / n if n else 0.0


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The true success rates that go together with what was seen."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    shrink = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / shrink
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / shrink
    return max(0.0, center - half), min(1.0, center + half)


def runs_needed(width: float, z: float = 1.96) -> int:
    """How many runs make the interval at most this wide, whatever the success rate."""
    return max(0, math.ceil((z / width) ** 2 - z**2))

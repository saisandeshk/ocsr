import math


def success_rate(successes: int, n: int) -> float:
    """The share of runs that succeeded, 0 without any runs."""
    ...


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The true success rates that go together with what was seen."""
    ...


def runs_needed(width: float, z: float = 1.96) -> int:
    """How many runs make the interval at most this wide, whatever the success rate."""
    ...

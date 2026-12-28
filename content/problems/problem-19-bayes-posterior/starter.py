import math


def posterior(
    prior: float, hit: float, false_alarm: float, results: list[bool]
) -> float:
    """The probability of being ill after these results, True for a positive one."""
    ...


def positives_needed(prior: float, hit: float, false_alarm: float, sure: float) -> int:
    """How many positive results in a row lead to at least this
    probability of being ill."""
    ...

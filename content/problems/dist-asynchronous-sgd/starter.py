from collections.abc import Callable


def descend(
    slope: Callable[[float], float], w: float, rate: float, delay: int, steps: int
) -> list[float]:
    """The weight at the start and after each step.

    Each step uses the slope at the weight of `delay` steps ago.
    """
    ...


def works(rate: float, delay: int) -> bool:
    """Whether steps of this rate lead to the lowest point of w ** 2 / 2,
    although the slopes are `delay` steps old."""
    ...


def largest_rate(delay: int) -> float:
    """The largest of the learning rates 0.01, 0.02,
    0.03, … that works with slopes that are `delay` steps old."""
    ...

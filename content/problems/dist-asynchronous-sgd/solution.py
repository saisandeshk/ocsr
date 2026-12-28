from collections.abc import Callable


def descend(
    slope: Callable[[float], float], w: float, rate: float, delay: int, steps: int
) -> list[float]:
    """The weight at the start and after each step.

    Each step uses the slope at the weight of `delay` steps ago.
    """
    path = [w]
    for t in range(steps):
        path.append(path[-1] - rate * slope(path[max(0, t - delay)]))
    return path


def works(rate: float, delay: int) -> bool:
    """Whether steps of this rate lead to the lowest point of w ** 2 / 2,
    although the slopes are `delay` steps old."""
    path = [abs(w) for w in descend(lambda w: w, 1.0, rate, delay, 2000)]
    return max(path[1001:]) < max(path[:1001])


def largest_rate(delay: int) -> float:
    """The largest of the learning rates 0.01, 0.02,
    0.03, … that works with slopes that are `delay` steps old."""
    k = 1
    while works((k + 1) / 100, delay):
        k += 1
    return k / 100

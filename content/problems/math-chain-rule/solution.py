from collections.abc import Callable

Step = tuple[Callable[[float], float], Callable[[float], float]]


def chain(steps: list[Step], x: float) -> tuple[float, float]:
    """The value and the slope at x of all functions, one after the other.

    steps: pairs (f, derivative of f).
    """
    slope = 1
    for f, df in steps:
        slope *= df(x)
        x = f(x)
    return x, slope

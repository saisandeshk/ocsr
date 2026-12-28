from collections.abc import Callable


def forward_difference(
    f: Callable[[float], float], x: float, eps: float = 1e-5
) -> float:
    """The slope of f from x to a point a little to the right."""
    return (f(x + eps) - f(x)) / eps


def central_difference(
    f: Callable[[float], float], x: float, eps: float = 1e-5
) -> float:
    """The slope of f between two points, one on each side of x."""
    return (f(x + eps) - f(x - eps)) / (2 * eps)

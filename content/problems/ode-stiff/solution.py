from collections.abc import Callable

Function = Callable[[float], float]


def forward(rate: float, g: Function, y: float, h: float, n: int) -> list[float]:
    """The values of y' = -rate * (y - g(t)), with the slope at the start of a step."""
    values = [y]
    for k in range(n):
        y -= h * rate * (y - g(k * h))
        values.append(y)
    return values


def backward(rate: float, g: Function, y: float, h: float, n: int) -> list[float]:
    """The same with the slope at the end of each step."""
    values = [y]
    for k in range(1, n + 1):
        y = (y + h * rate * g(k * h)) / (1 + h * rate)
        values.append(y)
    return values


def largest_step(rate: float) -> float:
    """The step length above which forward explodes."""
    return 2 / rate

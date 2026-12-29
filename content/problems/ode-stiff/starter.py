from collections.abc import Callable

Function = Callable[[float], float]


def forward(rate: float, g: Function, y: float, h: float, n: int) -> list[float]:
    """The values of y' = -rate * (y - g(t)), with the slope at the start of a step."""
    ...


def backward(rate: float, g: Function, y: float, h: float, n: int) -> list[float]:
    """The same with the slope at the end of each step."""
    ...


def largest_step(rate: float) -> float:
    """The step length above which forward explodes."""
    ...

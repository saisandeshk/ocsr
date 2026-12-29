from collections.abc import Callable
from math import cosh, exp, inf, pi, sinh

Function = Callable[[float], float]


def tail(p: float) -> float:
    """The area under x**-p from 1 to infinity."""
    return 1 / (p - 1) if p > 1 else inf


def head(p: float) -> float:
    """The area under x**-p from 0 to 1."""
    return 1 / (1 - p) if p < 1 else inf


def _steps() -> list[float]:
    return [k / 32 for k in range(-192, 193)]


def to_infinity(f: Function) -> float:
    """The area under f from 0 to infinity."""
    total = 0.0
    for t in _steps():
        x = exp(pi / 2 * sinh(t))
        total += f(x) * x * pi / 2 * cosh(t)
    return total / 32


def from_zero(f: Function, b: float) -> float:
    """The area under f from 0 to b, where f may be unbounded at 0."""
    total = 0.0
    for t in _steps():
        u = pi * sinh(t)
        x = b / (1 + exp(-u))
        total += f(x) * x / (1 + exp(u)) * pi * cosh(t)
    return total / 32

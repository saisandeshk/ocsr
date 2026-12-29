from collections.abc import Callable
from math import cosh, exp, inf, pi, sinh

Function = Callable[[float], float]


def tail(p: float) -> float:
    """The area under x**-p from 1 to infinity."""
    ...


def head(p: float) -> float:
    """The area under x**-p from 0 to 1."""
    ...


def to_infinity(f: Function) -> float:
    """The area under f from 0 to infinity."""
    ...


def from_zero(f: Function, b: float) -> float:
    """The area under f from 0 to b, where f may be unbounded at 0."""
    ...

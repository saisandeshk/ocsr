import math
from collections.abc import Callable


class Dual:
    """A number and its slope: by how much it changes when the input changes by 1."""

    def __init__(self, value: float, slope: float = 0.0):
        self.value, self.slope = value, slope

    def __repr__(self) -> str:
        return f"Dual({self.value}, {self.slope})"

    def __add__(self, other):
        ...

    def __neg__(self):
        ...

    def __sub__(self, other):
        ...

    def __rsub__(self, other):
        ...

    def __mul__(self, other):
        ...

    def __truediv__(self, other):
        ...

    def __rtruediv__(self, other):
        ...

    def __pow__(self, n: float):
        ...

    def exp(self) -> "Dual":
        ...

    def log(self) -> "Dual":
        ...

    def sin(self) -> "Dual":
        ...

    __radd__, __rmul__ = __add__, __mul__


def derivative(f: Callable, x: float) -> float:
    """The slope of f at x. f takes a Dual and returns a Dual or a plain number."""
    ...

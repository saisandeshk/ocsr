import math
from collections.abc import Callable


class Dual:
    """A number and its slope: by how much it changes when the input changes by 1."""

    def __init__(self, value: float, slope: float = 0.0):
        self.value, self.slope = value, slope

    def __repr__(self) -> str:
        return f"Dual({self.value}, {self.slope})"

    def __add__(self, other):
        b = _dual(other)
        return Dual(self.value + b.value, self.slope + b.slope)

    def __neg__(self):
        return Dual(-self.value, -self.slope)

    def __sub__(self, other):
        return self + -_dual(other)

    def __rsub__(self, other):
        return _dual(other) - self

    def __mul__(self, other):
        b = _dual(other)
        return Dual(self.value * b.value, self.slope * b.value + self.value * b.slope)

    def __truediv__(self, other):
        b = _dual(other)
        return Dual(
            self.value / b.value,
            (self.slope * b.value - self.value * b.slope) / b.value**2,
        )

    def __rtruediv__(self, other):
        return _dual(other) / self

    def __pow__(self, n: float):
        return Dual(self.value**n, n * self.value ** (n - 1) * self.slope)

    def exp(self) -> "Dual":
        return Dual(math.exp(self.value), math.exp(self.value) * self.slope)

    def log(self) -> "Dual":
        return Dual(math.log(self.value), self.slope / self.value)

    def sin(self) -> "Dual":
        return Dual(math.sin(self.value), math.cos(self.value) * self.slope)

    __radd__, __rmul__ = __add__, __mul__


def _dual(x) -> Dual:
    return x if isinstance(x, Dual) else Dual(x)


def derivative(f: Callable, x: float) -> float:
    """The slope of f at x. f takes a Dual and returns a Dual or a plain number."""
    return _dual(f(Dual(x, 1.0))).slope

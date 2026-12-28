import math


class Value:
    """A number, the values it was made from, and how it hands
    its gradient on to them."""

    def __init__(self, data: float, _children: tuple = ()):
        self.data = data
        self.grad = 0.0
        self._prev = set(_children)
        self._backward = lambda: None

    def __add__(self, other: "Value | float") -> "Value":
        """self + other."""
        ...

    def __mul__(self, other: "Value | float") -> "Value":
        """self * other."""
        ...

    def tanh(self) -> "Value":
        """The hyperbolic tangent of self."""
        ...

    __radd__, __rmul__ = __add__, __mul__

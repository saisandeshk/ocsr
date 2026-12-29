import math
from collections.abc import Callable


class Var:
    """A number that knows what it was made from."""

    def __init__(self, value, op=None, inputs=(), power=0):
        self.value, self.op = float(value), op
        self.inputs, self.power = inputs, power

    def __repr__(self):
        return f"Var({self.value})"

    def __add__(self, other):
        other = other if isinstance(other, Var) else Var(other)
        return Var(self.value + other.value, "+", (self, other))

    def __mul__(self, other):
        other = other if isinstance(other, Var) else Var(other)
        return Var(self.value * other.value, "*", (self, other))

    def __pow__(self, power: int):
        return Var(self.value**power, "**", (self,), power)

    __radd__, __rmul__ = __add__, __mul__

    def __neg__(self):
        return self * -1

    def __sub__(self, other):
        return self + -other

    def __rsub__(self, other):
        return -self + other

    def __truediv__(self, other):
        return self * (other**-1)

    def __rtruediv__(self, other):
        return self**-1 * other


def exp(x: Var) -> Var:
    return Var(math.exp(x.value), "exp", (x,))


def log(x: Var) -> Var:
    return Var(math.log(x.value), "log", (x,))


def sin(x: Var) -> Var:
    return Var(math.sin(x.value), "sin", (x,))


def cos(x: Var) -> Var:
    return Var(math.cos(x.value), "cos", (x,))


Function = Callable[..., Var]


def pull_back(node: Var, g: Var) -> list[Var]:
    """
    g: how much the output changes per unit of node
    returns: for each input of node, how much the output changes per unit of it
    """
    ...


def grad(output: Var, inputs: list[Var]) -> list[Var]:
    """returns: the derivative of output with respect to each of the inputs"""
    ...


def hessian_times(f: Function, x: list[float], v: list[float]) -> list[float]:
    """returns: the matrix of the second derivatives of f at x, times v"""
    ...


def newton(f: Function, x: list[float], steps: int) -> list[float]:
    """returns: the point after this number of steps of Newton's method"""
    ...


# Ready to use:


def solve(times: Callable[[list[float]], list[float]], b: list[float]) -> list[float]:
    """returns: the d with times(d) = b, by the method of conjugate gradients"""
    d, r, p = [0.0] * len(b), list(b), list(b)
    size = first = sum(a * a for a in r)
    for _ in range(2 * len(b)):
        if size <= 1e-28 * first:
            break
        q = times(p)
        step = size / sum(a * c for a, c in zip(p, q))
        d = [a + step * c for a, c in zip(d, p)]
        r = [a - step * c for a, c in zip(r, q)]
        before, size = size, sum(a * a for a in r)
        p = [a + size / before * c for a, c in zip(r, p)]
    return d

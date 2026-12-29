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
    x = node.inputs[0]
    match node.op:
        case "+":
            return [g, g]
        case "*":
            return [g * node.inputs[1], g * x]
        case "**" if node.power == 0:
            return [Var(0.0)]
        case "**":
            return [g * node.power * x ** (node.power - 1)]
        case "exp":
            return [g * node]
        case "log":
            return [g / x]
        case "sin":
            return [g * cos(x)]
        case "cos":
            return [-g * sin(x)]
    raise ValueError(node.op)


def in_order(output: Var) -> list[Var]:
    """returns: output and all it was made from, inputs before what is made of them"""
    found, seen, stack = [], set(), [(output, False)]
    while stack:
        node, inputs_done = stack.pop()
        if inputs_done:
            found.append(node)
        elif node not in seen:
            seen.add(node)
            stack.append((node, True))
            stack += [(x, False) for x in node.inputs]
    return found


def grad(output: Var, inputs: list[Var]) -> list[Var]:
    received = {output: Var(1.0)}
    for node in reversed(in_order(output)):
        if node.inputs:
            for x, g in zip(node.inputs, pull_back(node, received[node])):
                received[x] = received[x] + g if x in received else g
    return [received.get(x, Var(0.0)) for x in inputs]


def hessian_times(f: Function, x: list[float], v: list[float]) -> list[float]:
    point = [Var(a) for a in x]
    slope = grad(f(*point), point)
    along = sum((g * a for g, a in zip(slope, v)), Var(0.0))
    return [h.value for h in grad(along, point)]


def newton(f: Function, x: list[float], steps: int) -> list[float]:
    x = list(x)
    for _ in range(steps):
        point = [Var(a) for a in x]
        slope = [g.value for g in grad(f(*point), point)]
        step = solve(lambda v: hessian_times(f, x, v), slope)
        x = [a - d for a, d in zip(x, step)]
    return x


def solve(times: Callable[[list[float]], list[float]], b: list[float]) -> list[float]:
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

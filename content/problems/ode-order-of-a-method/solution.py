from collections.abc import Callable
from math import log2

State = list[float]
Slopes = Callable[[float, State], State]
Step = Callable[[Slopes, float, State, float], State]


def _move(y: State, c: float, k: State) -> State:
    return [a + c * b for a, b in zip(y, k)]


def euler(f: Slopes, t: float, y: State, h: float) -> State:
    """The state after one step of Euler's method."""
    return _move(y, h, f(t, y))


def rk4(f: Slopes, t: float, y: State, h: float) -> State:
    """The state after one step of the method of Runge and Kutta."""
    k1 = f(t, y)
    k2 = f(t + h / 2, _move(y, h / 2, k1))
    k3 = f(t + h / 2, _move(y, h / 2, k2))
    k4 = f(t + h, _move(y, h, k3))
    return [v + h / 6 * (p + 2 * q + 2 * r + s)
            for v, p, q, r, s in zip(y, k1, k2, k3, k4)]


def solve(step: Step, f: Slopes, y: State, a: float, b: float, n: int) -> State:
    """The state at the time b, after n equal steps from the state y at the time a."""
    h = (b - a) / n
    for i in range(n):
        y = step(f, a + i * h, y, h)
    return y


def order(
    step: Step, f: Slopes, y: State, a: float, b: float, n: int, exact: State
) -> float:
    """The order of a method, measured by halving the step."""

    def error(n: int) -> float:
        return max(abs(u - v) for u, v in zip(solve(step, f, y, a, b, n), exact))

    return log2(error(n) / error(2 * n))

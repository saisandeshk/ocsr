from collections.abc import Callable
from math import log2

State = list[float]
Slopes = Callable[[float, State], State]
Step = Callable[[Slopes, float, State, float], State]


def euler(f: Slopes, t: float, y: State, h: float) -> State:
    """The state after one step of Euler's method."""
    ...


def rk4(f: Slopes, t: float, y: State, h: float) -> State:
    """The state after one step of the method of Runge and Kutta."""
    ...


def solve(step: Step, f: Slopes, y: State, a: float, b: float, n: int) -> State:
    """The state at the time b, after n equal steps from the state y at the time a."""
    ...


def order(
    step: Step, f: Slopes, y: State, a: float, b: float, n: int, exact: State
) -> float:
    """The order of a method, measured by halving the step."""
    ...

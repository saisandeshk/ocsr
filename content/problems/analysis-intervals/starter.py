from math import inf

Interval = tuple[float, float]
State = dict[str, Interval]


def value(expr, state: State) -> Interval:
    """The interval in which the value of an expression lies.

    expr: a whole number, a name, ("+", left, right) or ("-", left, right).
    """
    ...


def split(state: State, x: str, limit: int) -> tuple[State | None, State | None]:
    """What is left of a state where x < limit holds, and where it does not hold.
    None for a side that cannot happen."""
    ...


def run(program: list, state: State | None) -> State | None:
    """The state after a program that begins in this one,
    or None if no run gets there."""
    ...


# Ready to use:


def join(a: State | None, b: State | None) -> State | None:
    """The smallest state that contains both. None is a state that no run reaches."""
    if a is None or b is None:
        return b if a is None else a
    return {v: (min(a[v][0], b[v][0]), max(a[v][1], b[v][1])) for v in a}

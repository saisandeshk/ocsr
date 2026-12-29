from math import inf

Interval = tuple[float, float]
State = dict[str, Interval]


def value(expr, state: State) -> Interval:
    """The interval in which the value of an expression lies.

    expr: a whole number, a name, ("+", left, right) or ("-", left, right).
    """
    if isinstance(expr, str):
        return state[expr]
    if isinstance(expr, int):
        return expr, expr
    sign, left, right = expr
    (a, b), (c, d) = value(left, state), value(right, state)
    return (a + c, b + d) if sign == "+" else (a - d, b - c)


def split(state: State, x: str, limit: int) -> tuple[State | None, State | None]:
    """What is left of a state where x < limit holds, and where it does not hold.
    None for a side that cannot happen."""
    low, high = state[x]
    yes, no = (low, min(high, limit - 1)), (max(low, limit), high)
    return tuple({**state, x: s} if s[0] <= s[1] else None for s in (yes, no))


def run(program: list, state: State | None) -> State | None:
    """The state after a program that begins in this one,
    or None if no run gets there."""
    for statement in program:
        if state is None:
            return None
        if statement[0] == "set":
            _, x, expr = statement
            state = {**state, x: value(expr, state)}
        elif statement[0] == "if":
            _, x, limit, then, other = statement
            yes, no = split(state, x, limit)
            state = join(run(then, yes), run(other, no))
        else:
            state = loop(statement, state)
    return state


def loop(statement: tuple, entry: State) -> State | None:
    """The state after a loop that is reached with this state."""
    _, x, limit, body = statement
    head = entry
    while True:
        after = join(entry, run(body, split(head, x, limit)[0]))
        wider = widen(head, after)
        if wider == head:
            return split(after, x, limit)[1]
        head = wider


def widen(old: State, new: State) -> State:
    """The old state, with each border that the new one crosses moved to infinity."""
    return {
        v: (low if new[v][0] >= low else -inf, high if new[v][1] <= high else inf)
        for v, (low, high) in old.items()
    }


# Ready to use:


def join(a: State | None, b: State | None) -> State | None:
    """The smallest state that contains both. None is a state that no run reaches."""
    if a is None or b is None:
        return b if a is None else a
    return {v: (min(a[v][0], b[v][0]), max(a[v][1], b[v][1])) for v in a}

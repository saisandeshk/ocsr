Linear = tuple[int, int]


def value(expr, state: dict[str, Linear]) -> Linear:
    """An expression as (a, b), which stands for a * x + b with the input x.

    expr: a whole number, a name, ("+", left, right), ("-", left, right)
    or ("*", whole number, right).
    """
    if isinstance(expr, str):
        return state[expr]
    if isinstance(expr, int):
        return 0, expr
    sign, left, right = expr
    (a, b), (c, d) = value(left, state), value(right, state)
    if sign == "*":
        return b * c, b * d
    return (a + c, b + d) if sign == "+" else (a - c, b - d)


def inputs_below(left: Linear, right: Linear, low: int, high: int) -> tuple[int, int]:
    """The first and the last x from low to high with left < right.
    If there is none, the first is larger than the last."""
    a, b = left[0] - right[0], right[1] - left[1]  # a * x < b
    if a > 0:
        return low, min(high, (b - 1) // a)
    if a < 0:
        return max(low, -b // -a + 1), high
    return (low, high) if b > 0 else (low, low - 1)


def paths(
    program: list[tuple], low: int, high: int, steps: int = 1000
) -> list[tuple[int, int, str]]:
    """Every way through the program, as (first input, last input, how it ends)."""
    found = []
    todo = [(0, {"x": (1, 0)}, low, high, 0)]
    while todo:
        at, state, low, high, done = todo.pop()
        if low > high:
            continue
        if at == len(program):
            found.append((low, high, "end"))
        elif program[at][0] == "crash":
            found.append((low, high, "crash"))
        elif done == steps:
            found.append((low, high, "unfinished"))
        elif program[at][0] == "set":
            _, name, expr = program[at]
            state = {**state, name: value(expr, state)}
            todo.append((at + 1, state, low, high, done + 1))
        else:
            _, left, right, target = program[at]
            left, right = value(left, state), value(right, state)
            yes = inputs_below(left, right, low, high)
            # Not left < right means right <= left, and so right < left + 1.
            no = inputs_below(right, (left[0], left[1] + 1), low, high)
            todo.append((target, state, *yes, done + 1))
            todo.append((at + 1, state, *no, done + 1))
    return sorted(found)

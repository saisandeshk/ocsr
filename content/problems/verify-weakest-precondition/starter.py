from collections.abc import Iterable

Expr = int | str | tuple
State = dict[str, int]


def substitute(expr: Expr, x: str, value: Expr) -> Expr:
    """The expression with each x in it replaced by the expression value."""
    ...


def weakest(program: list[tuple], goal: Expr) -> tuple[Expr, list[Expr]]:
    """What has to hold before the program so that the goal holds after it,
    and a list of formulas for its loops that have to be true in every state."""
    ...


def counterexample(
    start: Expr, program: list[tuple], goal: Expr, states: Iterable[State]
) -> State | None:
    """The first state that breaks the proof of "from start, the program leads
    to the goal", or None."""
    ...


# Ready to use:


def value(expr: Expr, state: State) -> int | bool:
    """The value of an expression or a formula in a state."""
    if isinstance(expr, str):
        return state[expr]
    if isinstance(expr, int):
        return expr
    kind, first, *rest = expr
    a = value(first, state)
    if kind == "not":
        return not a
    if kind in ("and", "implies") and not a:
        return kind == "implies"
    b = value(rest[0], state)
    if kind in ("and", "implies"):
        return bool(b)
    return {"+": a + b, "-": a - b, "*": a * b, "==": a == b, "<=": a <= b}[kind]


def show(expr: Expr) -> str:
    """An expression as one would write it."""
    if not isinstance(expr, tuple):
        return str(expr)
    if expr[0] == "not":
        return f"not {show(expr[1])}"
    return f"({show(expr[1])} {expr[0]} {show(expr[2])})"

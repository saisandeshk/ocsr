Linear = tuple[int, int]


def value(expr, state: dict[str, Linear]) -> Linear:
    """An expression as (a, b), which stands for a * x + b with the input x.

    expr: a whole number, a name, ("+", left, right), ("-", left, right)
    or ("*", whole number, right).
    """
    ...


def inputs_below(left: Linear, right: Linear, low: int, high: int) -> tuple[int, int]:
    """The first and the last x from low to high with left < right.
    If there is none, the first is larger than the last."""
    ...


def paths(
    program: list[tuple], low: int, high: int, steps: int = 1000
) -> list[tuple[int, int, str]]:
    """Every way through the program, as (first input, last input, how it ends)."""
    ...

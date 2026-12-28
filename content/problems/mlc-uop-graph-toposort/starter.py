Expr = int | str | tuple


def to_program(expr: Expr) -> list[tuple]:
    """The instructions that compute expr, each different one once,
    inputs before the operations that use them.

    expr: a whole number, a name, or (op, left, right) with op "+", "-" or "*".
    """
    ...


def run(program: list[tuple], values: dict[str, int]) -> int:
    """The result of the last instruction. values: a number for each variable."""
    ...

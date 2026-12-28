Expr = int | str | tuple


def simplify(expr: Expr) -> Expr:
    """The expression without needless work, simplified from the inside to the outside.

    expr: a whole number, a name, or (op, left, right) with op "+", "-" or "*".
    """
    ...

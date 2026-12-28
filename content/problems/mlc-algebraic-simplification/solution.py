Expr = int | str | tuple


def simplify(expr: Expr) -> Expr:
    """The expression without needless work, simplified from the inside to the outside.

    expr: a whole number, a name, or (op, left, right) with op "+", "-" or "*".
    """
    if not isinstance(expr, tuple):
        return expr
    op, a, b = expr[0], simplify(expr[1]), simplify(expr[2])
    if isinstance(a, int) and isinstance(b, int):
        return a + b if op == "+" else a - b if op == "-" else a * b
    if op == "-" and a == b or op == "*" and (a == 0 or b == 0):
        return 0
    same = (
        1 if op == "*" else 0
    )  # what may stand on one side without changing the other
    if b == same:
        return a
    if a == same and op != "-":
        return b
    return (op, a, b)

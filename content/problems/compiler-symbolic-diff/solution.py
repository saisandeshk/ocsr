Expr = int | str | tuple[str, "Expr", "Expr"]


def derivative(e: Expr, by: str) -> Expr:
    """The derivative of an expression by a variable,
    without parts that are 0 or a factor of 1."""
    if not isinstance(e, tuple):
        return 1 if e == by else 0
    op, a, b = e
    da, db = derivative(a, by), derivative(b, by)
    if op == "+":
        return plus(da, db)
    return plus(times(da, b), times(a, db))


def plus(a: Expr, b: Expr) -> Expr:
    """a + b, where a 0 is left out."""
    return b if a == 0 else a if b == 0 else ("+", a, b)


def times(a: Expr, b: Expr) -> Expr:
    """a * b, where a 0 makes everything 0 and a 1 is left out."""
    return 0 if 0 in (a, b) else b if a == 1 else a if b == 1 else ("*", a, b)


def size(e: Expr) -> tuple[int, int]:
    """How many operations there are when it is written out,
    and how many different ones."""
    seen: dict[Expr, int] = {}

    def count(e: Expr) -> int:
        if not isinstance(e, tuple):
            return 0
        if e not in seen:
            seen[e] = 1 + count(e[1]) + count(e[2])
        return seen[e]

    return count(e), len(seen)

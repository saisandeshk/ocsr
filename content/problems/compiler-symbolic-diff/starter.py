Expr = int | str | tuple[str, "Expr", "Expr"]


def derivative(e: Expr, by: str) -> Expr:
    """The derivative of an expression by a variable,
    without parts that are 0 or a factor of 1."""
    ...


def size(e: Expr) -> tuple[int, int]:
    """How many operations there are when it is written out,
    and how many different ones."""
    ...

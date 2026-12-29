Clause = tuple[int, ...]


def propagate(
    clauses: list[Clause], known: dict[int, bool]
) -> tuple[list[Clause], dict[int, bool]] | None:
    """Draws all conclusions from clauses with a single open literal. Returns what is
    left of the clauses, and all values that are known then. None at a contradiction."""
    ...


def solve(
    clauses: list[Clause], known: dict[int, bool] | None = None
) -> dict[int, bool] | None:
    """Values with which every clause is true, or None if there are none."""
    ...


def follows(clauses: list[Clause], claim: Clause) -> bool:
    """Whether the claim is true for all values with which every clause is true."""
    ...

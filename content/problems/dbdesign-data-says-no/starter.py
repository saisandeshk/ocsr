from itertools import combinations


def counterexample(
    rows: list[dict], left: list[str], right: list[str]
) -> tuple[int, int] | None:
    """The numbers of two rows that agree in all columns of left and differ in one of
    right, or None if there are no such rows."""
    ...


def determinants(rows: list[dict], column: str) -> list[tuple[str, ...]]:
    """The smallest sets of other columns that nothing in the rows speaks against,
    shorter ones first."""
    ...

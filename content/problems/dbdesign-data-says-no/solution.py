from itertools import combinations


def counterexample(
    rows: list[dict], left: list[str], right: list[str]
) -> tuple[int, int] | None:
    """The numbers of two rows that agree in all columns of left and differ in one of
    right, or None if there are no such rows."""
    first: dict[tuple, int] = {}  # values on the left -> the first row with them
    for j, row in enumerate(rows):
        i = first.setdefault(tuple(row[c] for c in left), j)
        if any(rows[i][c] != row[c] for c in right):
            return i, j
    return None


def determinants(rows: list[dict], column: str) -> list[tuple[str, ...]]:
    """The smallest sets of other columns that nothing in the rows speaks against,
    shorter ones first."""
    others = [c for c in rows[0] if c != column]
    found: list[tuple[str, ...]] = []
    for size in range(len(others) + 1):
        for left in combinations(others, size):
            if any(set(small) <= set(left) for small in found):
                continue
            if counterexample(rows, left, [column]) is None:
                found.append(left)
    return found

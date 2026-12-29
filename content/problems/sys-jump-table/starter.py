Cases = list[tuple[list[int], str]]


def table(cases: Cases, default: str) -> tuple[int, int, list[str]]:
    """The smallest and the largest value, and where each value from the one
    to the other leads."""
    ...


def jump(x: int, low: int, high: int, targets: list[str], default: str) -> str:
    """Where x leads, found with one comparison and one look into the table."""
    ...


def plan(cases: Cases, density: float = 0.4) -> list[list[int]]:
    """The values in rising order, cut into groups: a table for each group of
    4 or more, and a comparison for each single value."""
    ...

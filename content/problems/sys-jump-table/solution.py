Cases = list[tuple[list[int], str]]


def table(cases: Cases, default: str) -> tuple[int, int, list[str]]:
    """The smallest and the largest value, and where each value from the one
    to the other leads."""
    leads = {value: code for values, code in cases for value in values}
    low, high = min(leads), max(leads)
    return low, high, [leads.get(value, default) for value in range(low, high + 1)]


def jump(x: int, low: int, high: int, targets: list[str], default: str) -> str:
    """Where x leads, found with one comparison and one look into the table."""
    index = (x - low) % 2**32
    return default if index > high - low else targets[index]


def plan(cases: Cases, density: float = 0.4) -> list[list[int]]:
    """The values in rising order, cut into groups: a table for each group of
    4 or more, and a comparison for each single value."""
    left = sorted(value for values, _ in cases for value in values)
    groups = []
    while left:
        size = len(left)
        while size >= 4 and size < density * (left[size - 1] - left[0] + 1):
            size -= 1
        size = size if size >= 4 else 1
        groups.append(left[:size])
        left = left[size:]
    return groups

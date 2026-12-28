def shared_rows(table: list[list]) -> list[list[int]]:
    """The indexes of rows that are one and the same list,
    a group for each list that stands there more than once."""
    places: dict[int, list[int]] = {}
    for i, row in enumerate(table):
        places.setdefault(id(row), []).append(i)
    return [group for group in places.values() if len(group) > 1]


def independent(table: list[list]) -> list[list]:
    """A new table with the same values, in which every row is a list of its own."""
    return [list(row) for row in table]

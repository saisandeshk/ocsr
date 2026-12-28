def centered(values: list[float]) -> list[float]:
    """A new list with the mean subtracted from every number.

    The old one stays as it is.
    """
    if not values:
        return []
    mean = sum(values) / len(values)
    return [v - mean for v in values]


def center(values: list[float]) -> None:
    """Subtracts the mean from every number of this list, in the list itself."""
    values[:] = centered(values)

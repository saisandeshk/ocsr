import numpy as np


def encode(values: list) -> list[tuple[object, int]]:
    """The runs of equal neighbors, in order: pairs of a value and how often
    it follows on itself."""
    runs: list[tuple[object, int]] = []
    for value in values:
        if runs and runs[-1][0] == value:
            runs[-1] = (value, runs[-1][1] + 1)
        else:
            runs.append((value, 1))
    return runs


def group_sum(
    runs: list[tuple[object, int]], amounts: np.ndarray
) -> dict[object, float]:
    """The sum of the amounts for each value of the column that the runs stand for.

    amounts: (rows,).
    """
    sums: dict[object, float] = {}
    start = 0
    for value, count in runs:
        sums[value] = sums.get(value, 0.0) + float(amounts[start : start + count].sum())
        start += count
    return sums

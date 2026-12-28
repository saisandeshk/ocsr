import numpy as np


def encode(values: list) -> list[tuple[object, int]]:
    """The runs of equal neighbors, in order: pairs of a value and how often
    it follows on itself."""
    ...


def group_sum(
    runs: list[tuple[object, int]], amounts: np.ndarray
) -> dict[object, float]:
    """The sum of the amounts for each value of the column that the runs stand for.

    amounts: (rows,).
    """
    ...

import itertools

import numpy as np


def joint_probability(
    x: list[int], parents: list[list[int]], tables: list[np.ndarray]
) -> float:
    """The probability that each variable i has the value x[i]."""
    ...


def ask(
    query: int,
    known: dict[int, int],
    parents: list[list[int]],
    tables: list[np.ndarray],
) -> np.ndarray:
    """The probability of each value of the variable `query`, given the known values."""
    ...

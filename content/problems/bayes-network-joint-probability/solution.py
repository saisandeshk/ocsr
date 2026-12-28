import itertools

import numpy as np


def joint_probability(
    x: list[int], parents: list[list[int]], tables: list[np.ndarray]
) -> float:
    """The probability that each variable i has the value x[i]."""
    p = 1.0
    for value, above, table in zip(x, parents, tables):
        p *= table[(*(x[j] for j in above), value)]
    return float(p)


def ask(
    query: int,
    known: dict[int, int],
    parents: list[list[int]],
    tables: list[np.ndarray],
) -> np.ndarray:
    """The probability of each value of the variable `query`, given the known values."""
    choices = [
        [known[i]] if i in known else range(table.shape[-1])
        for i, table in enumerate(tables)
    ]
    total = np.zeros(tables[query].shape[-1])
    for x in itertools.product(*choices):
        total[x[query]] += joint_probability(x, parents, tables)
    return total / total.sum()

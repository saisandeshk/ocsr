from collections import Counter

import numpy as np


def make_codes(values: list[str], at_least: int = 1) -> dict[str, int]:
    """The codes 1, 2, 3, ... for all names that occur at least so often,
    in the order of their first appearance."""
    frequent = [name for name, count in Counter(values).items() if count >= at_least]
    return {name: code for code, name in enumerate(frequent, start=1)}


def look_up(values: list[str], codes: dict[str, int]) -> np.ndarray:
    """The code of each name, (N,), and 0 for those that have none."""
    return np.array([codes.get(value, 0) for value in values], dtype=int)


def network_input(
    numbers: np.ndarray, codes: np.ndarray, tables: list[np.ndarray]
) -> np.ndarray:
    """The numbers (N, F), and beside them the row of each code from its table.

    codes: (N, C). tables: (K_c, d_c) each.
    """
    return np.concatenate(
        [numbers, *(table[column] for table, column in zip(tables, codes.T))], axis=1
    )


def table_gradients(
    grad: np.ndarray, codes: np.ndarray, tables: list[np.ndarray]
) -> list[np.ndarray]:
    """The gradient for each table, in its shape,
    from the one for the result of network_input."""
    grads, start = [], grad.shape[1] - sum(table.shape[1] for table in tables)
    for table, column in zip(tables, codes.T):
        end = start + table.shape[1]
        total = np.zeros(table.shape)
        np.add.at(total, column, grad[:, start:end])
        grads.append(total)
        start = end
    return grads

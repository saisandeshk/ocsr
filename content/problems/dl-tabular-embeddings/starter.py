from collections import Counter

import numpy as np


def make_codes(values: list[str], at_least: int = 1) -> dict[str, int]:
    """The codes 1, 2, 3, ... for all names that occur at least so often,
    in the order of their first appearance."""
    ...


def look_up(values: list[str], codes: dict[str, int]) -> np.ndarray:
    """The code of each name, (N,), and 0 for those that have none."""
    ...


def network_input(
    numbers: np.ndarray, codes: np.ndarray, tables: list[np.ndarray]
) -> np.ndarray:
    """The numbers (N, F), and beside them the row of each code from its table.

    codes: (N, C). tables: (K_c, d_c) each.
    """
    ...


def table_gradients(
    grad: np.ndarray, codes: np.ndarray, tables: list[np.ndarray]
) -> list[np.ndarray]:
    """The gradient for each table, in its shape,
    from the one for the result of network_input."""
    ...

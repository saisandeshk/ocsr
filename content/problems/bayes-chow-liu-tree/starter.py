import itertools

import numpy as np

from _load import load_solution

bits_about = load_solution("math-mutual-information").bits_about


def chow_liu_tree(X: np.ndarray) -> list[tuple[int, int]]:
    """The D - 1 edges (i, j), i < j, of the tree over the columns with the most bits.

    X: (N, D), whole numbers.
    """
    ...


def total_bits(X: np.ndarray, edges: list[tuple[int, int]]) -> float:
    """The mutual information of the two ends of each edge, added up."""
    ...

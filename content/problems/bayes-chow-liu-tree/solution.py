import itertools

import numpy as np

from _load import load_solution

bits_about = load_solution("math-mutual-information").bits_about


def chow_liu_tree(X: np.ndarray) -> list[tuple[int, int]]:
    """The D - 1 edges (i, j), i < j, of the tree over the columns with the most bits.

    X: (N, D), whole numbers.
    """
    D = X.shape[1]
    bits = {
        (i, j): bits_about(X[:, i], X[:, j])
        for i, j in itertools.combinations(range(D), 2)
    }
    group, edges = list(range(D)), []
    for i, j in sorted(bits, key=bits.get, reverse=True):
        old, new = group[i], group[j]
        if old != new:
            edges.append((i, j))
            group = [new if g == old else g for g in group]
    return sorted(edges)


def total_bits(X: np.ndarray, edges: list[tuple[int, int]]) -> float:
    """The mutual information of the two ends of each edge, added up."""
    return float(sum(bits_about(X[:, i], X[:, j]) for i, j in edges))

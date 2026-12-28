import numpy as np


def refine(A: np.ndarray, colors: np.ndarray) -> np.ndarray:
    """One round: new colors, (N,), from the old ones, (N,),
    and those of the neighbors."""
    ...


def stable_colors(A: np.ndarray) -> np.ndarray:
    """The colors, (N,), when no round finds a difference any more."""
    ...


def told_apart(A: np.ndarray, B: np.ndarray) -> bool:
    """True if the colors show that two graphs are different."""
    ...


# Ready to use:


def graph(N: int, edges: list[tuple[int, int]]) -> np.ndarray:
    """The matrix of a graph with N nodes and these edges, (N, N)."""
    A = np.zeros((N, N))
    for i, j in edges:
        A[i, j] = A[j, i] = 1
    return A

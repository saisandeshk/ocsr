import numpy as np


def refine(A: np.ndarray, colors: np.ndarray) -> np.ndarray:
    """One round: new colors, (N,), from the old ones, (N,),
    and those of the neighbors."""
    signatures = [
        (int(own), tuple(sorted(colors[row > 0].tolist())))
        for own, row in zip(colors, A)
    ]
    place = {signature: i for i, signature in enumerate(sorted(set(signatures)))}
    return np.array([place[signature] for signature in signatures])


def stable_colors(A: np.ndarray) -> np.ndarray:
    """The colors, (N,), when no round finds a difference any more."""
    colors = np.zeros(len(A), dtype=int)
    while True:
        finer = refine(A, colors)
        if finer.max() == colors.max():
            return colors
        colors = finer


def told_apart(A: np.ndarray, B: np.ndarray) -> bool:
    """True if the colors show that two graphs are different."""
    if len(A) != len(B):
        return True
    zeros = np.zeros_like(A)
    colors = stable_colors(np.block([[A, zeros], [zeros, B]]))
    return sorted(colors[: len(A)]) != sorted(colors[len(A) :])


# Ready to use:


def graph(N: int, edges: list[tuple[int, int]]) -> np.ndarray:
    """The matrix of a graph with N nodes and these edges, (N, N)."""
    A = np.zeros((N, N))
    for i, j in edges:
        A[i, j] = A[j, i] = 1
    return A

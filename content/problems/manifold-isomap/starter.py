import numpy as np

from _load import load_solution

classical_mds = load_solution("manifold-classical-mds").classical_mds


def neighbor_graph(X: np.ndarray, k: int) -> np.ndarray:
    """The lengths of the edges, (N, N): 0 on the diagonal,
    and inf where there is no edge. X: (N, D)."""
    ...


def shortest_ways(G: np.ndarray) -> np.ndarray:
    """The length of the shortest way between each two points along
    the edges, (N, N)."""
    ...


def isomap(X: np.ndarray, k: int, dims: int) -> np.ndarray:
    """A map, (N, dims), whose distances are close to the ways
    from neighbor to neighbor."""
    ...

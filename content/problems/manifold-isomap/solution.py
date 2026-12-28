import numpy as np

from _load import load_solution

classical_mds = load_solution("manifold-classical-mds").classical_mds


def neighbor_graph(X: np.ndarray, k: int) -> np.ndarray:
    """The lengths of the edges, (N, N): 0 on the diagonal,
    and inf where there is no edge. X: (N, D)."""
    distances = np.linalg.norm(X[:, None] - X, axis=2)
    others = distances.copy()
    np.fill_diagonal(others, np.inf)
    nearest = np.argsort(others, axis=1, kind="stable")[:, :k]
    G = np.full(distances.shape, np.inf)
    rows = np.arange(len(X))[:, None]
    G[rows, nearest] = distances[rows, nearest]
    np.fill_diagonal(G, 0)
    return np.minimum(G, G.T)


def shortest_ways(G: np.ndarray) -> np.ndarray:
    """The length of the shortest way between each two points along
    the edges, (N, N)."""
    G = G.copy()
    for m in range(len(G)):
        G = np.minimum(G, G[:, [m]] + G[[m]])
    return G


def isomap(X: np.ndarray, k: int, dims: int) -> np.ndarray:
    """A map, (N, dims), whose distances are close to the ways
    from neighbor to neighbor."""
    ways = shortest_ways(neighbor_graph(X, k))
    if np.isinf(ways).any():
        raise ValueError("the graph falls into pieces, take more neighbors")
    return classical_mds(ways, dims)[0]

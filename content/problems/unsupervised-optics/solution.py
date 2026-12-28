import numpy as np


def optics(X: np.ndarray, min_points: int) -> tuple[np.ndarray, np.ndarray]:
    """(order, reach): the walk through all points, (N,),
    and what it cost to reach each point, (N,). X: (N, D)."""
    N = len(X)
    if not 1 <= min_points <= N:
        raise ValueError("min_points has to lie between 1 and the number of points")
    distances = np.linalg.norm(X[:, None] - X, axis=2)
    core = np.sort(distances, axis=1)[:, min_points - 1]
    reach, visited, order = np.full(N, np.inf), np.zeros(N, dtype=bool), []
    for _ in range(N):
        p = int(np.where(visited, np.inf, reach).argmin()) if order else 0
        visited[p] = True
        order.append(p)
        cost = np.maximum(core[p], distances[p])
        reach = np.where(visited, reach, np.minimum(reach, cost))
    return np.array(order), reach


def valleys(order: np.ndarray, reach: np.ndarray, eps: float) -> np.ndarray:
    """A group number for each point, (N,): each point that costs more than eps
    begins a new group."""
    starts = reach[order] > eps
    starts[0] = True
    labels = np.empty(len(order), dtype=int)
    labels[order] = np.cumsum(starts) - 1
    return labels

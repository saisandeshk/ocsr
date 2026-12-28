import numpy as np


def exact_values(P: np.ndarray, R: np.ndarray, gamma: float) -> np.ndarray:
    """The value of each room, (S,).

    P: (S, S), the probability to go from row to column. R: (S,).
    """
    return np.linalg.solve(np.eye(len(R)) - gamma * P, R)


def watched_values(walks: list[list[int]], R: np.ndarray, gamma: float) -> np.ndarray:
    """The mean discounted sum from the first visit of each room on, (S,),
    or nan if no walk has entered it."""
    total, seen = np.zeros(len(R)), np.zeros(len(R))
    for walk in walks:
        first, later = {}, 0.0
        for room in reversed(walk):
            later = R[room] + gamma * later
            first[room] = later
        for room, value in first.items():
            total[room] += value
            seen[room] += 1
    return np.divide(total, seen, out=np.full(len(R), np.nan), where=seen > 0)


def error_of(estimate: np.ndarray, exact: np.ndarray) -> float:
    """The largest difference over all rooms with an estimate."""
    return float(np.nanmax(np.abs(estimate - exact)))

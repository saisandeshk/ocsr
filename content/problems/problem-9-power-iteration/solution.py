import numpy as np


def power_iteration(
    A: np.ndarray, v: np.ndarray, tolerance: float = 1e-10, limit: int = 10_000
) -> tuple[float, np.ndarray, int]:
    """The largest eigenvalue of A, (N, N), its vector of length 1, (N,),
    and the number of steps from the start v."""
    v = v / np.linalg.norm(v)
    steps, change = 0, np.inf
    while change > tolerance and steps < limit:
        new = A @ v
        new = new / np.linalg.norm(new)
        change = np.abs(new - v).max()
        v = new
        steps += 1
    return float(v @ A @ v), v, steps

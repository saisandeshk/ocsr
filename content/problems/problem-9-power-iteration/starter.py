import numpy as np


def power_iteration(
    A: np.ndarray, v: np.ndarray, tolerance: float = 1e-10, limit: int = 10_000
) -> tuple[float, np.ndarray, int]:
    """The largest eigenvalue of A, (N, N), its vector of length 1, (N,),
    and the number of steps from the start v."""
    ...

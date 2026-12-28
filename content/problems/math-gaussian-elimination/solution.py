import numpy as np


def solve_linear(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The x with A x = b.

    A: (N, N). b: (N,). Returns (N,). A ValueError if there is no single solution.
    """
    rows = np.column_stack([A, b]).astype(float)
    n = len(rows)
    for k in range(n):
        best = k + np.abs(rows[k:, k]).argmax()
        if abs(rows[best, k]) <= 1e-12:
            raise ValueError("there is no single solution")
        rows[[k, best]] = rows[[best, k]]
        for i in range(k + 1, n):
            rows[i] -= rows[i, k] / rows[k, k] * rows[k]
    x = np.zeros(n)
    for i in reversed(range(n)):
        x[i] = (rows[i, n] - rows[i, :n] @ x) / rows[i, i]
    return x

import numpy as np


def eigen_pairs(A: np.ndarray) -> list[tuple[float, np.ndarray]]:
    """The two eigenvalues of A, (2, 2), the larger one first,
    each with its vector of length 1, (2,)."""
    (a, b), (c, d) = A
    middle, half = (a + d) / 2, np.sqrt((a - d) ** 2 / 4 + b * c)
    pairs = []
    for value in (middle + half, middle - half):
        p, q = max(
            (a - value, b), (c, d - value), key=lambda row: abs(row[0]) + abs(row[1])
        )
        vector = np.array([-q, p]) / np.hypot(p, q)
        if vector[np.abs(vector).round(12).argmax()] < 0:
            vector = -vector
        pairs.append((float(value), vector))
    return pairs


def after(A: np.ndarray, x: np.ndarray, steps: int) -> np.ndarray:
    """A times A times ... times x, with so many steps. x and the result: (2,)."""
    (big, v), (small, w) = eigen_pairs(A)
    alpha, beta = np.linalg.solve(np.column_stack([v, w]), x)
    return alpha * big**steps * v + beta * small**steps * w

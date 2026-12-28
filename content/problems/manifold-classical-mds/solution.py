import numpy as np


def classical_mds(D: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """(places, values): points with these distances, (N, k), and all eigenvalues, (N,),
    descending. D: (N, N)."""
    B = -0.5 * D**2
    B = B - B.mean(axis=0) - B.mean(axis=1, keepdims=True) + B.mean()
    values, vectors = np.linalg.eigh(B)
    values, vectors = values[::-1], vectors[:, ::-1]
    return vectors[:, :k] * np.sqrt(np.maximum(values[:k], 0)), values

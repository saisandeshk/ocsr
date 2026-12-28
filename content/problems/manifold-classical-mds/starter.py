import numpy as np


def classical_mds(D: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """(places, values): points with these distances, (N, k), and all eigenvalues, (N,),
    descending. D: (N, N)."""
    ...

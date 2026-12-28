import numpy as np


def eigen_pairs(A: np.ndarray) -> list[tuple[float, np.ndarray]]:
    """The two eigenvalues of A, (2, 2), the larger one first,
    each with its vector of length 1, (2,)."""
    ...


def after(A: np.ndarray, x: np.ndarray, steps: int) -> np.ndarray:
    """A times A times ... times x, with so many steps. x and the result: (2,)."""
    ...

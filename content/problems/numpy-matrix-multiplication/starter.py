import numpy as np


def costs(A: np.ndarray, B: np.ndarray, C: np.ndarray) -> tuple[int, int]:
    """The multiplications for (A B) C and for A (B C).

    A: (M, K). B: (K, L). C: (L, N).
    """
    ...


def product_of_three(A: np.ndarray, B: np.ndarray, C: np.ndarray) -> np.ndarray:
    """A B C, with the brackets where they cost less. Returns (M, N)."""
    ...

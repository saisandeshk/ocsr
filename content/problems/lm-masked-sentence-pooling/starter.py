import numpy as np


def pool_sentence(hidden: np.ndarray, mask: np.ndarray, mode: str) -> np.ndarray:
    """One vector for each sentence.

    hidden: (B, T, d). mask: (B, T), 1 for a real token. Result: (B, d).
    """
    ...

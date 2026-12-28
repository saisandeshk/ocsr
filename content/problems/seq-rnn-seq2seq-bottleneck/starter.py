import numpy as np


def encode(words: np.ndarray, E: np.ndarray, R: np.ndarray) -> np.ndarray:
    """The memory (D,) after the last of S words.

    words: (S,). E: (V, D), a vector for each word. R: (D, D).
    """
    ...


def decode(h: np.ndarray, length: int, E: np.ndarray, R: np.ndarray) -> list[int]:
    """The words that a memory h (D,) was made from, in the order of the sentence."""
    ...

import numpy as np


def encode(words: np.ndarray, E: np.ndarray, R: np.ndarray) -> np.ndarray:
    """The memory (D,) after the last of S words.

    words: (S,). E: (V, D), a vector for each word. R: (D, D).
    """
    h = np.zeros(E.shape[1])
    for word in words:
        h = R @ h + E[word]
    return h


def decode(h: np.ndarray, length: int, E: np.ndarray, R: np.ndarray) -> list[int]:
    """The words that a memory h (D,) was made from, in the order of the sentence."""
    words = []
    for _ in range(length):
        word = int(np.argmax(E @ h))
        words.append(word)
        h = R.T @ (h - E[word])
    return words[::-1]

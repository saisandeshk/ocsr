import numpy as np


def look_up(
    query: np.ndarray, keys: np.ndarray, values: np.ndarray, sharpness: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    """A mix of all values (n, m), weighted by how well their keys (n, d) fit
    the query (d,): answer and weights."""
    ...


def each_looks_at_all(x: np.ndarray) -> np.ndarray:
    """Every word of a text (T, d) as a mix of all words, itself included, (T, d)."""
    ...

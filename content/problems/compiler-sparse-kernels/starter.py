import numpy as np

Csr = tuple[np.ndarray, np.ndarray, np.ndarray]


def to_csr(A: np.ndarray) -> Csr:
    """What is not 0 in A, (R, C): the values, their columns,
    and where each row begins, (R + 1,)."""
    ...


def times(csr: Csr, x: np.ndarray) -> np.ndarray:
    """The matrix times x: (C,) -> (R,)."""
    ...


def most_stored(rows: int, columns: int, slower: int) -> tuple[int, int]:
    """With how many numbers that are not 0 the short form still needs no more memory,
    and no more time."""
    ...

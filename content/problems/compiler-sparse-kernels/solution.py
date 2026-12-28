import numpy as np

Csr = tuple[np.ndarray, np.ndarray, np.ndarray]


def to_csr(A: np.ndarray) -> Csr:
    """What is not 0 in A, (R, C): the values, their columns,
    and where each row begins, (R + 1,)."""
    rows, columns = np.nonzero(A)
    starts = np.concatenate([[0], np.cumsum(np.count_nonzero(A, axis=1))])
    return A[rows, columns], columns, starts


def times(csr: Csr, x: np.ndarray) -> np.ndarray:
    """The matrix times x: (C,) -> (R,)."""
    values, columns, starts = csr
    rows = np.repeat(np.arange(len(starts) - 1), np.diff(starts))
    return np.bincount(rows, weights=values * x[columns], minlength=len(starts) - 1)


def most_stored(rows: int, columns: int, slower: int) -> tuple[int, int]:
    """With how many numbers that are not 0 the short form still needs no more memory,
    and no more time."""
    return (rows * columns - (rows + 1)) // 2, rows * columns // slower

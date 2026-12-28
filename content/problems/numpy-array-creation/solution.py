import numpy as np

Gappy = tuple[np.ndarray, np.ndarray]


def with_gaps(values: list[int | None]) -> Gappy:
    """The numbers as int64, (N,), with a 0 at each None, and a mask, (N,),
    that says which are known."""
    known = np.array([value is not None for value in values], dtype=bool)
    return np.array(
        [0 if value is None else value for value in values], dtype=np.int64
    ), known


def add(a: Gappy, b: Gappy) -> Gappy:
    """The sum of two arrays with gaps, each a pair (numbers, known).

    It is known where both are.
    """
    known = a[1] & b[1]
    return np.where(known, a[0] + b[0], 0), known


def survives(ids: np.ndarray) -> np.ndarray:
    """Which numbers are still the same after a trip through float64.

    ids: (N,) of int64. Returns (N,) of bool.
    """
    return ids.astype(np.float64).astype(np.int64) == ids

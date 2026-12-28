import numpy as np

Gappy = tuple[np.ndarray, np.ndarray]


def with_gaps(values: list[int | None]) -> Gappy:
    """The numbers as int64, (N,), with a 0 at each None, and a mask, (N,),
    that says which are known."""
    ...


def add(a: Gappy, b: Gappy) -> Gappy:
    """The sum of two arrays with gaps, each a pair (numbers, known).

    It is known where both are.
    """
    ...


def survives(ids: np.ndarray) -> np.ndarray:
    """Which numbers are still the same after a trip through float64.

    ids: (N,) of int64. Returns (N,) of bool.
    """
    ...

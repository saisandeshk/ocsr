import numpy as np


def exact_values(P: np.ndarray, R: np.ndarray, gamma: float) -> np.ndarray:
    """The value of each room, (S,).

    P: (S, S), the probability to go from row to column. R: (S,).
    """
    ...


def watched_values(walks: list[list[int]], R: np.ndarray, gamma: float) -> np.ndarray:
    """The mean discounted sum from the first visit of each room on, (S,),
    or nan if no walk has entered it."""
    ...


def error_of(estimate: np.ndarray, exact: np.ndarray) -> float:
    """The largest difference over all rooms with an estimate."""
    ...

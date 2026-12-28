import numpy as np


def gain_and_ratio(column: np.ndarray, labels: np.ndarray) -> tuple[float, float]:
    """How much the values of a column tell about the labels, in bits,
    and how much per bit of the column. Both (N,)."""
    ...


def choose(table: dict[str, np.ndarray], labels: np.ndarray) -> str:
    """The column with the largest ratio among those whose gain is at least
    the mean gain."""
    ...

import numpy as np


def change(before: np.ndarray, after: np.ndarray) -> tuple[float, float]:
    """How many points of 100 were lost between two answers to the same questions, (n,),
    and the error of this number."""
    ...


def tax(
    before: dict[str, np.ndarray], after: dict[str, np.ndarray]
) -> tuple[float, list[str]]:
    """The mean loss over all tests, and the tests with a loss of more than two errors,
    the largest first."""
    ...

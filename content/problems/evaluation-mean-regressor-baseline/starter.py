import numpy as np


def best_constant(y: np.ndarray, loss: str, q: float = 0.5) -> float:
    """The single number with the smallest loss on these values.

    loss: "squared", "absolute" or "pinball".
    """
    ...


def constant_error(
    y_train: np.ndarray, y_test: np.ndarray, loss: str, q: float = 0.5
) -> float:
    """The mean loss on the test values of the number that is best
    for the training values."""
    ...

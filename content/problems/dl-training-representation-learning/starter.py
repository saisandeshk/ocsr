import numpy as np


def shared_directions(X: np.ndarray, Y: np.ndarray, k: int) -> np.ndarray:
    """The k directions (D, k) in which the weights of all tasks lie best.

    X: (N, D). Y: (N, T), a column per task.
    """
    ...


def few_shot(x: np.ndarray, y: np.ndarray, U: np.ndarray | None = None) -> np.ndarray:
    """The weights (D,) of a new task from n examples,
    within the directions U (D, k) if given. x: (n, D). y: (n,)."""
    ...

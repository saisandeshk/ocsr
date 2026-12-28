import numpy as np


def action_values(
    V: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float
) -> np.ndarray:
    """What each action is worth in each state, (S, A).

    V: (S,). P: (S, A, S). R: (S, A).
    """
    ...


def plan(
    P: np.ndarray, R: np.ndarray, gamma: float, tolerance: float = 1e-8
) -> tuple[np.ndarray, np.ndarray, int]:
    """The worth of each state, (S,), the best action in it, (S,),
    and the number of rounds."""
    ...

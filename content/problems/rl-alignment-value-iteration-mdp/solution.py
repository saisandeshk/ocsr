import numpy as np


def action_values(
    V: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float
) -> np.ndarray:
    """What each action is worth in each state, (S, A).

    V: (S,). P: (S, A, S). R: (S, A).
    """
    return R + gamma * P @ V


def plan(
    P: np.ndarray, R: np.ndarray, gamma: float, tolerance: float = 1e-8
) -> tuple[np.ndarray, np.ndarray, int]:
    """The worth of each state, (S,), the best action in it, (S,),
    and the number of rounds."""
    V, change, rounds = np.zeros(len(R)), np.inf, 0
    while change > tolerance:
        new = action_values(V, P, R, gamma).max(axis=1)
        V, change, rounds = new, np.abs(new - V).max(), rounds + 1
    return V, action_values(V, P, R, gamma).argmax(axis=1), rounds

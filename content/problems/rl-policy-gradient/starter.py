import numpy as np


def values(
    theta: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float
) -> tuple[np.ndarray, np.ndarray]:
    """V, (S,), and Q, (S, A), for the player with these scores.

    theta, R: (S, A). P: (S, A, S).
    """
    ...


def goal(
    theta: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float, start: np.ndarray
) -> float:
    """The discounted reward that the player gets on average,
    if it begins in state s with start[s]."""
    ...


def visits(
    theta: np.ndarray, P: np.ndarray, gamma: float, start: np.ndarray
) -> np.ndarray:
    """How often the player is in each state, (S,), later visits discounted."""
    ...


def gradient(
    theta: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float, start: np.ndarray
) -> np.ndarray:
    """The derivative of the goal with respect to every score, (S, A)."""
    ...

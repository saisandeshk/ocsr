import numpy as np


def policy(theta: np.ndarray) -> np.ndarray:
    odds = np.exp(theta - theta.max(axis=1, keepdims=True))
    return odds / odds.sum(axis=1, keepdims=True)


def steps(theta: np.ndarray, P: np.ndarray) -> np.ndarray:
    """The probability to go from state to state, (S, S),
    if the actions are chosen by the player."""
    return np.einsum("sa,sat->st", policy(theta), P)


def values(
    theta: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float
) -> tuple[np.ndarray, np.ndarray]:
    """V, (S,), and Q, (S, A), for the player with these scores.

    theta, R: (S, A). P: (S, A, S).
    """
    mean_reward = (policy(theta) * R).sum(axis=1)
    V = np.linalg.solve(np.eye(len(R)) - gamma * steps(theta, P), mean_reward)
    return V, R + gamma * P @ V


def goal(
    theta: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float, start: np.ndarray
) -> float:
    """The discounted reward that the player gets on average,
    if it begins in state s with start[s]."""
    return float(start @ values(theta, P, R, gamma)[0])


def visits(
    theta: np.ndarray, P: np.ndarray, gamma: float, start: np.ndarray
) -> np.ndarray:
    """How often the player is in each state, (S,), later visits discounted."""
    return np.linalg.solve(np.eye(len(start)) - gamma * steps(theta, P).T, start)


def gradient(
    theta: np.ndarray, P: np.ndarray, R: np.ndarray, gamma: float, start: np.ndarray
) -> np.ndarray:
    """The derivative of the goal with respect to every score, (S, A)."""
    V, Q = values(theta, P, R, gamma)
    return visits(theta, P, gamma, start)[:, None] * policy(theta) * (Q - V[:, None])

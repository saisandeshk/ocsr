import numpy as np


def win_rate(wins: np.ndarray) -> float:
    """The share of wins, (N,), in which a tie, 0.5, counts as half of one."""
    return float(np.mean(wins))


def at_equal_length(
    wins: np.ndarray, new_length: np.ndarray, old_length: np.ndarray
) -> tuple[float, float]:
    """The win rate if both answers were equally long,
    and how much the length counts."""
    X = np.column_stack([np.ones(len(wins)), np.log(new_length / old_length)])
    theta = np.zeros(2)
    for _ in range(25):
        p = _sigma(X @ theta)
        theta = theta - np.linalg.solve(
            X.T @ (X * (p * (1 - p))[:, None]), X.T @ (p - wins)
        )
    return float(_sigma(theta[0])), float(theta[1])


def _sigma(z: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-z))

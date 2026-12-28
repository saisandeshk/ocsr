import numpy as np


def double_targets(
    r: np.ndarray,
    done: np.ndarray,
    next_net: np.ndarray,
    next_frozen: np.ndarray,
    gamma: float,
) -> np.ndarray:
    """The goals (B,).

    r, done: (B,). next_net, next_frozen: the values of both networks at the next
    states, (B, K).
    """
    ...


def gap(next_net: np.ndarray, next_frozen: np.ndarray) -> float:
    """By how much the largest frozen value is above the chosen one,
    on average over the batch."""
    ...

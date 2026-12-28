import numpy as np


def judged(next_net: np.ndarray, next_frozen: np.ndarray) -> np.ndarray:
    """The frozen value of the action that the learning network would take, (B,)."""
    return next_frozen[np.arange(len(next_net)), next_net.argmax(axis=1)]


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
    return r + gamma * (1 - done) * judged(next_net, next_frozen)


def gap(next_net: np.ndarray, next_frozen: np.ndarray) -> float:
    """By how much the largest frozen value is above the chosen one,
    on average over the batch."""
    return float((next_frozen.max(axis=1) - judged(next_net, next_frozen)).mean())

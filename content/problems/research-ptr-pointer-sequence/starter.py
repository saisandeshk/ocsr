import numpy as np


def point(q: np.ndarray, E: np.ndarray, weights: tuple, used: np.ndarray) -> np.ndarray:
    """The probability of each input that is not used, (n,). q: (d,). E: (n, d).
    used: (n,), truth values.

    weights: W_e (d, a), W_q (d, a) and v (a,).
    """
    ...


def pointer_sequence(q: np.ndarray, E: np.ndarray, weights: tuple) -> list[int]:
    """All n positions, in the order in which the network points at them
    from the state q (d,)."""
    ...


def sequence_loss(
    q: np.ndarray, E: np.ndarray, weights: tuple, order: list[int]
) -> float:
    """The negative logarithm of the probability of pointing in the given order."""
    ...

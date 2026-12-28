import numpy as np


def log_point(
    q: np.ndarray, E: np.ndarray, weights: tuple, used: np.ndarray
) -> np.ndarray:
    """The logarithm of the probability of each input, (n,),
    and -inf for what is used."""
    W_e, W_q, v = weights
    scores = np.where(used, -np.inf, np.tanh(E @ W_e + q @ W_q) @ v)
    return scores - np.logaddexp.reduce(scores)


def point(q: np.ndarray, E: np.ndarray, weights: tuple, used: np.ndarray) -> np.ndarray:
    """The probability of each input that is not used, (n,). q: (d,). E: (n, d).
    used: (n,), truth values.

    weights: W_e (d, a), W_q (d, a) and v (a,).
    """
    return np.exp(log_point(q, E, weights, used))


def pointer_sequence(q: np.ndarray, E: np.ndarray, weights: tuple) -> list[int]:
    """All n positions, in the order in which the network points at them
    from the state q (d,)."""
    used, order = np.zeros(len(E), dtype=bool), []
    for _ in range(len(E)):
        j = int(np.argmax(log_point(q, E, weights, used)))
        order.append(j)
        used[j], q = True, E[j]
    return order


def sequence_loss(
    q: np.ndarray, E: np.ndarray, weights: tuple, order: list[int]
) -> float:
    """The negative logarithm of the probability of pointing in the given order."""
    used, loss = np.zeros(len(E), dtype=bool), 0.0
    for j in order:
        loss -= log_point(q, E, weights, used)[j]
        used[j], q = True, E[j]
    return float(loss)

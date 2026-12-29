import numpy as np


def follow(losses: np.ndarray, step: float) -> np.ndarray:
    """The shares of the advisers on each day, from the costs of the days before it.

    losses: (T, n), between 0 and 1. Returns (T, n).
    """
    before = np.zeros(losses.shape)
    before[1:] = np.cumsum(losses[:-1], axis=0)
    return shares(before, step)


def solve_game(M: np.ndarray, rounds: int) -> tuple[np.ndarray, np.ndarray]:
    """Good mixes for both sides of a game: the rows (n,), the columns (m,).

    M: (n, m), what the row player pays to the column player, between 0 and 1.
    """
    n, m = M.shape
    step = np.sqrt(2 * np.log(n) / rounds)
    total, p_sum, answers = np.zeros(n), np.zeros(n), np.zeros(m)
    for _ in range(rounds):
        p = shares(total, step)
        j = np.argmax(p @ M)
        p_sum += p
        answers[j] += 1
        total += M[:, j]
    return p_sum / rounds, answers / rounds


def shares(total: np.ndarray, step: float) -> np.ndarray:
    """A softmax of -step * total over the last axis. The smallest sum becomes 0."""
    w = np.exp(-step * (total - total.min(axis=-1, keepdims=True)))
    return w / w.sum(axis=-1, keepdims=True)


# Ready to use:


def bounds(M: np.ndarray, p: np.ndarray, q: np.ndarray) -> tuple[float, float]:
    """What the column player gets at least with q, and the row player pays at most
    with p. The value of the game lies between them."""
    return float((M @ q).min()), float((p @ M).max())

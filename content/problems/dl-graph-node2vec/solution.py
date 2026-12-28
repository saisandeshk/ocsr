import numpy as np


def step_probabilities(
    A: np.ndarray, before: int, now: int, p: float, q: float
) -> np.ndarray:
    """The probability of each node to be next, (N,),
    for a walker that went from `before` to `now`."""
    factor = np.where(A[before] > 0, 1, 1 / q)
    factor[before] = 1 / p
    weights = factor * A[now]
    return weights / weights.sum()


def walk(
    A: np.ndarray, start: int, length: int, p: float, q: float, rng: np.random.Generator
) -> np.ndarray:
    """One walk of `length` nodes that begins at `start`, (length,)."""
    nodes = [start]
    while len(nodes) < length:
        now = nodes[-1]
        chances = (
            A[now] / A[now].sum()
            if len(nodes) == 1
            else step_probabilities(A, nodes[-2], now, p, q)
        )
        nodes.append(rng.choice(len(A), p=chances))
    return np.array(nodes)

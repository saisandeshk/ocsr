import numpy as np


def hop(
    u: np.ndarray, keys: np.ndarray, values: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The state (d,) after one look at the memory,
    and the weight of each sentence, (n,). keys, values: (n, d)."""
    scores = keys @ u
    p = np.exp(scores - scores.max())
    p = p / p.sum()
    return u + p @ values, p


def run_hops(
    u: np.ndarray, memory: list[tuple[np.ndarray, np.ndarray]]
) -> tuple[np.ndarray, np.ndarray]:
    """The state (d,) after all hops, and the weights of each, (hops, n).

    memory: (keys, values) for each hop.
    """
    looks = []
    for keys, values in memory:
        u, p = hop(u, keys, values)
        looks.append(p)
    return u, np.array(looks) if looks else np.zeros((0, 0))

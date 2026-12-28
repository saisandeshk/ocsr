import numpy as np


def balance_loss(probs: np.ndarray, chosen: np.ndarray) -> float:
    """1 for an even load, up to E if one expert gets everything.

    probs: (N, E). chosen: an expert each, (N,).
    """
    N, E = probs.shape
    share = np.bincount(chosen, minlength=E) / N
    return float(E * share @ probs.mean(axis=0))


def adjust(bias: np.ndarray, load: np.ndarray, step: float) -> np.ndarray:
    """The bias (E,) one step lower for each expert above the mean load,
    and one step higher for each below."""
    return bias - step * np.sign(load * len(load) - load.sum())


def even_out(
    scores: np.ndarray, step: float, rounds: int
) -> tuple[np.ndarray, np.ndarray]:
    """The bias (E,) after so many rounds, and the share of the words of each expert
    in each round, (rounds, E)."""
    N, E = scores.shape
    bias, shares = np.zeros(E), np.empty((rounds, E))
    for r in range(rounds):
        load = np.bincount((scores + bias).argmax(axis=1), minlength=E)
        shares[r] = load / N
        bias = adjust(bias, load, step)
    return bias, shares

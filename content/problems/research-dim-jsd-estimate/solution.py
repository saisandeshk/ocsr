import numpy as np


def softplus(x: np.ndarray) -> np.ndarray:
    """ln(1 + e^x) for each entry, without an overflow."""
    return np.logaddexp(0, x)


def jsd_estimate(same: np.ndarray, other: np.ndarray) -> float:
    """How good a judge is, from its scores for pairs that belong together
    and for pairs that do not."""
    return float(-softplus(-same).mean() - softplus(other).mean())


def infomax(pieces: np.ndarray, summaries: np.ndarray, W: np.ndarray) -> float:
    """The same for all pieces, (N, M, D), and all summaries, (N, G), of a batch,
    with the weights W, (D, G)."""
    scores = pieces @ W @ summaries.T
    own = np.eye(len(pieces), dtype=bool)
    scores = scores.transpose(0, 2, 1)
    return jsd_estimate(scores[own], scores[~own])

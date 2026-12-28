import numpy as np


def bilinear_scores(C: np.ndarray, W: np.ndarray, Z: np.ndarray) -> np.ndarray:
    """How well each continuation, a row of Z, (N, B), fits each context,
    a row of C, (N, A): (N, N)."""
    ...


def cpc_loss(scores: np.ndarray) -> float:
    """The mean loss if each context, a row of the scores, (N, N),
    has to find the continuation on the diagonal."""
    ...


def mi_bound(scores: np.ndarray) -> float:
    """What the scores, (N, N), prove about the mutual information, in nats."""
    ...

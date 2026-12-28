import numpy as np


def expected_place(h: np.ndarray, W_p: np.ndarray, v_p: np.ndarray, S: int) -> float:
    """The place between 0 and S that a state h (d_t,) expects to look at.

    W_p: (d_t, k). v_p: (k,).
    """
    return float(S / (1 + np.exp(-np.tanh(h @ W_p) @ v_p)))


def local_attention(
    h: np.ndarray, H: np.ndarray, p: float, D: float, W: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """The context (d_s,) and the weights (S,) of the words within the distance D
    of the place p.

    h: (d_t,), the state of the writer. H: (S, d_s), a row for each word.
    W: (d_t, d_s), or None for the dot product.
    """
    scores = H @ (h if W is None else h @ W)
    away = np.arange(len(H)) - p
    scores = np.where(np.abs(away) <= D, scores, -np.inf)
    shares = np.exp(scores - scores.max())
    weights = shares / shares.sum() * np.exp(-2 * (away / D) ** 2)
    return weights @ H, weights

import numpy as np


def similarities(Z: np.ndarray) -> np.ndarray:
    """The cosines of all rows, with -inf for each row with itself."""
    U = Z / np.linalg.norm(Z, axis=1, keepdims=True)
    S = U @ U.T
    np.fill_diagonal(S, -np.inf)
    return S


def nt_xent(Z: np.ndarray, temperature: float = 0.5) -> float:
    """The mean loss of finding the partner of each view.

    Z: (2N, D), rows 2k and 2k + 1 belong together.
    """
    scores = similarities(Z) / temperature
    rows = np.arange(len(Z))
    largest = scores.max(axis=1)
    log_total = largest + np.log(np.exp(scores - largest[:, None]).sum(axis=1))
    return float((log_total - scores[rows, rows ^ 1]).mean())


def found(Z: np.ndarray) -> float:
    """The share of rows of Z, (2N, D), whose most similar other row
    is their partner."""
    return float((similarities(Z).argmax(axis=1) == np.arange(len(Z)) ^ 1).mean())

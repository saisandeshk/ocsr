import numpy as np


def expect(
    heads: np.ndarray, tosses: np.ndarray, shares: np.ndarray, p: np.ndarray
) -> tuple[np.ndarray, float]:
    """How probable each coin is for each row, (N, K),
    and the logarithm of the likelihood. heads, tosses: (N,)."""
    ...


def maximize(
    heads: np.ndarray, tosses: np.ndarray, r: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """(shares, p), (K,) each, if every row counts for each coin
    with its probability r, (N, K)."""
    ...


def em(
    heads: np.ndarray,
    tosses: np.ndarray,
    shares: np.ndarray,
    p: np.ndarray,
    rounds: int,
) -> tuple[np.ndarray, np.ndarray, list[float]]:
    """(shares, p, totals) after so many rounds of both steps."""
    ...

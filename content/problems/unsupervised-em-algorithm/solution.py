import numpy as np


def expect(
    heads: np.ndarray, tosses: np.ndarray, shares: np.ndarray, p: np.ndarray
) -> tuple[np.ndarray, float]:
    """How probable each coin is for each row, (N, K),
    and the logarithm of the likelihood. heads, tosses: (N,)."""
    logs = (
        np.log(shares)
        + heads[:, None] * np.log(p)
        + (tosses - heads)[:, None] * np.log(1 - p)
    )
    largest = logs.max(axis=1, keepdims=True)
    parts = np.exp(logs - largest)
    total = parts.sum(axis=1, keepdims=True)
    return parts / total, float((largest + np.log(total)).sum())


def maximize(
    heads: np.ndarray, tosses: np.ndarray, r: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """(shares, p), (K,) each, if every row counts for each coin
    with its probability r, (N, K)."""
    return r.mean(axis=0), heads @ r / (tosses @ r)


def em(
    heads: np.ndarray,
    tosses: np.ndarray,
    shares: np.ndarray,
    p: np.ndarray,
    rounds: int,
) -> tuple[np.ndarray, np.ndarray, list[float]]:
    """(shares, p, totals) after so many rounds of both steps."""
    totals = []
    for _ in range(rounds):
        r, total = expect(heads, tosses, shares, p)
        shares, p = maximize(heads, tosses, r)
        totals.append(total)
    return shares, p, totals

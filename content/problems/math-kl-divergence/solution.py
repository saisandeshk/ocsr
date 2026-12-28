import numpy as np

from _load import load_solution

entropy = load_solution("math-entropy").entropy
cross_entropy = load_solution("math-cross-entropy").cross_entropy


def kl_divergence(p: np.ndarray, q: np.ndarray, base: float = 2.0) -> float:
    """What it costs on top, per draw, to believe in q while p is true. Both (K,)."""
    return max(0.0, cross_entropy(p, q, base) - entropy(p, base))


def closest(p: np.ndarray, candidates: np.ndarray, reverse: bool = False) -> int:
    """The row of candidates, (M, K), with the smallest KL(p || row),
    or KL(row || p) if reverse."""
    return int(
        np.argmin(
            [
                kl_divergence(q, p) if reverse else kl_divergence(p, q)
                for q in candidates
            ]
        )
    )

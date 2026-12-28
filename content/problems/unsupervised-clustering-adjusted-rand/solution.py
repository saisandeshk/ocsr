import numpy as np


def _pairs(sizes: np.ndarray) -> float:
    """The number of pairs inside groups of these sizes."""
    return float((sizes * (sizes - 1.0)).sum() / 2)


def _counts(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float, float]:
    """The pairs that are together in a, in b, in both, and all pairs."""
    i, j = (np.unique(labels, return_inverse=True)[1] for labels in (a, b))
    together = np.unique(i * (j.max() + 1) + j, return_counts=True)[1]
    return (
        _pairs(np.bincount(i)),
        _pairs(np.bincount(j)),
        _pairs(together),
        _pairs(np.array([len(i)])),
    )


def rand_index(a: np.ndarray, b: np.ndarray) -> float:
    """The share of all pairs of points on which two clusterings, (N,) each,
    give the same answer."""
    in_a, in_b, both, total = _counts(a, b)
    return (total - in_a - in_b + 2 * both) / total


def adjusted_rand_index(a: np.ndarray, b: np.ndarray) -> float:
    """The same, so that random labels have 0 on average and equal clusterings 1."""
    in_a, in_b, both, total = _counts(a, b)
    chance, best = in_a * in_b / total, (in_a + in_b) / 2
    return 1.0 if best == chance else (both - chance) / (best - chance)

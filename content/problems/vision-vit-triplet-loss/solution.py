import numpy as np


def triplet_loss(Z: np.ndarray, triplets: np.ndarray, margin: float) -> float:
    """The mean loss of the triplets (a, p, n), (T, 3),
    which are row numbers of the points Z, (N, D)."""
    if len(triplets) == 0:
        return 0.0
    a, p, n = Z[triplets[:, 0]], Z[triplets[:, 1]], Z[triplets[:, 2]]
    near, far = ((a - p) ** 2).sum(axis=1), ((a - n) ** 2).sum(axis=1)
    return float(np.maximum(0, near - far + margin).mean())


def all_triplets(labels: np.ndarray) -> np.ndarray:
    """All (a, p, n) with a and p of one person and n of another, (T, 3).

    labels is (N,).
    """
    same = labels[:, None] == labels
    pairs = same & ~np.eye(len(labels), dtype=bool)
    return np.argwhere(pairs[:, :, None] & ~same[:, None, :])


def semi_hard(Z: np.ndarray, labels: np.ndarray, margin: float) -> np.ndarray:
    """For each pair (a, p) the closest n that is further than p,
    if it is within the margin, (T, 3)."""
    d = ((Z[:, None] - Z) ** 2).sum(axis=2)
    chosen = []
    for a, p in np.argwhere(labels[:, None] == labels):
        if a != p:
            allowed = np.where((labels != labels[a]) & (d[a] > d[a, p]), d[a], np.inf)
            n = allowed.argmin()
            if allowed[n] < d[a, p] + margin:
                chosen.append((a, p, n))
    return np.array(chosen, dtype=int).reshape(-1, 3)

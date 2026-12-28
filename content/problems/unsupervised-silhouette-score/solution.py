import numpy as np


def silhouette_score(X: np.ndarray, labels: np.ndarray) -> float:
    """How much nearer the points are to their own group than to the next one,
    on average, from -1 to 1.

    X: (N, D). labels: (N,), the group of each point.
    """
    names, group, size = np.unique(labels, return_inverse=True, return_counts=True)
    if len(names) < 2:
        return 0.0
    points = np.arange(len(X))
    distances = np.linalg.norm(X[:, None] - X, axis=2)
    sums = np.stack(
        [distances[:, group == g].sum(axis=1) for g in range(len(names))], axis=1
    )  # (N, groups)

    a = sums[points, group] / np.maximum(size[group] - 1, 1)  # without the point itself
    means = sums / size
    means[points, group] = np.inf
    b = means.min(axis=1)

    larger = np.maximum(a, b)
    s = np.divide(
        b - a, larger, out=np.zeros(len(X)), where=(larger > 0) & (size[group] > 1)
    )
    return float(s.mean())

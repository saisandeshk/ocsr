import numpy as np


def join_closest(
    X: np.ndarray, clusters: int, link: str
) -> tuple[np.ndarray, list[float]]:
    """Joins the two closest clusters until so many are left.

    X: (N, d). Returns labels (N,) and the distances.
    """
    if link not in ("single", "complete"):
        raise ValueError(f"unknown link {link!r}")
    either = np.minimum if link == "single" else np.maximum
    N = len(X)
    table = np.sqrt(((X[:, None] - X[None]) ** 2).sum(axis=-1))
    np.fill_diagonal(table, np.inf)
    labels, heights = np.arange(N), []
    for _ in range(N - clusters):
        a, b = divmod(
            int(table.argmin()), N
        )  # a < b, since the first of equal places is taken
        heights.append(float(table[a, b]))
        table[a] = table[:, a] = either(table[a], table[b])
        table[b] = table[:, b] = table[a, a] = np.inf
        labels[labels == b] = a
    return np.unique(labels, return_inverse=True)[1], heights

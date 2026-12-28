import numpy as np

Summary = tuple[int, np.ndarray, float]


def summary(X: np.ndarray) -> Summary:
    """(number, sum, sum of the squared lengths) of some points, (N, D)."""
    return len(X), X.sum(axis=0), float((X**2).sum())


def join(a: Summary, b: Summary) -> Summary:
    """The summary of two heaps together."""
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def radius(a: Summary) -> float:
    """The root of the mean squared distance of the points to their center."""
    n, s, q = a
    return float(np.sqrt(max(q / n - ((s / n) ** 2).sum(), 0)))


def birch(X: np.ndarray, threshold: float) -> list[Summary]:
    """Summaries of small heaps, each with a radius of at most the threshold,
    from one pass through X, (N, D)."""
    heaps: list[Summary] = []
    for x in X:
        point = summary(x[None])
        if heaps:
            nearest = min(
                range(len(heaps)),
                key=lambda i: ((heaps[i][1] / heaps[i][0] - x) ** 2).sum(),
            )
            together = join(heaps[nearest], point)
            if radius(together) <= threshold:
                heaps[nearest] = together
                continue
        heaps.append(point)
    return heaps

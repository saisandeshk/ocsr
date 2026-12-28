import numpy as np


def best_judge(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    """For each place, the share of real ones, p, among real and forged, q.

    All (X,). 0.5 where there are none.
    """
    both = p + q
    return np.divide(p, both, out=np.full(p.shape, 0.5), where=both > 0)


def value(d: np.ndarray, p: np.ndarray, q: np.ndarray) -> float:
    """What a judge d, (X,), collects from real pictures p and forged ones q.

    A place with probability 0 gives 0.
    """
    with np.errstate(divide="ignore"):
        real, fake = p > 0, q > 0
        return float(
            (p[real] * np.log(d[real])).sum() + (q[fake] * np.log(1 - d[fake])).sum()
        )


def jensen_shannon(p: np.ndarray, q: np.ndarray) -> float:
    """The distance between p and q, (X,), that the best judge can see.

    From 0 to ln 2.
    """
    m = (p + q) / 2
    return float(
        sum((x[x > 0] * np.log(x[x > 0] / m[x > 0])).sum() for x in (p, q)) / 2
    )

import numpy as np


def best_judge(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    """For each place, the share of real ones, p, among real and forged, q.

    All (X,). 0.5 where there are none.
    """
    ...


def value(d: np.ndarray, p: np.ndarray, q: np.ndarray) -> float:
    """What a judge d, (X,), collects from real pictures p and forged ones q.

    A place with probability 0 gives 0.
    """
    ...


def jensen_shannon(p: np.ndarray, q: np.ndarray) -> float:
    """The distance between p and q, (X,), that the best judge can see.

    From 0 to ln 2.
    """
    ...

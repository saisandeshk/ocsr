import numpy as np


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    """How far two people, (N,) labels each, agree beyond chance:
    0 for chance, 1 for always."""
    ...


def weighted_kappa(a: np.ndarray, b: np.ndarray) -> float:
    """The same for grades, where a large difference counts more than a small one.

    a, b: (N,), numbers.
    """
    ...

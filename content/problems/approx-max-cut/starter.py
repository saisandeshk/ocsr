import numpy as np


def spread(
    W: np.ndarray, dim: int, rounds: int, rng: np.random.Generator
) -> np.ndarray:
    """An arrow of length 1 for each point, turned away from those of its neighbors.

    W: (n, n), symmetric. Returns (n, dim).
    """
    ...


def cut_by_planes(
    W: np.ndarray, V: np.ndarray, tries: int, rng: np.random.Generator
) -> tuple[float, np.ndarray]:
    """The best cut that random planes make: its weight, and who is on the one side.

    W: (n, n), V: (n, dim). The side is (n,), bool.
    """
    ...


def upper_bound(W: np.ndarray, V: np.ndarray) -> float:
    """A weight that no cut exceeds, whatever the arrows V are."""
    ...

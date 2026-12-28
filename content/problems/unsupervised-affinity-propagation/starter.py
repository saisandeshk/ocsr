import numpy as np


def responsibilities(S: np.ndarray, A: np.ndarray) -> np.ndarray:
    """How much better each k is for each i than the best alternative, (N, N)."""
    ...


def availabilities(R: np.ndarray) -> np.ndarray:
    """How much support each k has from others than i, (N, N)."""
    ...


def affinity_propagation(
    S: np.ndarray, damping: float = 0.5, rounds: int = 200
) -> np.ndarray:
    """The number of the representative of each point, (N,).

    S: (N, N), with the preferences on the diagonal.
    """
    ...

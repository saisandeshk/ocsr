import numpy as np


def magnitude_prune(weight: np.ndarray, sparsity: float) -> np.ndarray:
    """A copy in which the smallest weights are 0,
    as many as the share `sparsity` of all, rounded down. Any shape."""
    ...


def prune_together(
    weights: dict[str, np.ndarray], sparsity: float
) -> dict[str, np.ndarray]:
    """The same for several layers at once: the smallest weights of all of them go,
    wherever they are."""
    ...

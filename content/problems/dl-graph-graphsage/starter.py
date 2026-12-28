from collections.abc import Callable

import numpy as np


def sample(options: np.ndarray, size: int, rng: np.random.Generator) -> np.ndarray:
    """At most `size` different entries of `options`, (n,), picked at random."""
    ...


def embed(
    node: int,
    features: Callable[[int], np.ndarray],
    neighbors: Callable[[int], np.ndarray],
    weights: list[np.ndarray],
    sizes: list[int],
    rng: np.random.Generator,
) -> np.ndarray:
    """The features of one node after len(weights) layers.

    Layer k asks sizes[k] neighbors.
    """
    ...

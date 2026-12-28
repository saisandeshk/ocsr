from collections.abc import Callable

import numpy as np


def sample(options: np.ndarray, size: int, rng: np.random.Generator) -> np.ndarray:
    """At most `size` different entries of `options`, (n,), picked at random."""
    return options if len(options) <= size else rng.choice(options, size, replace=False)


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
    if not weights:
        return features(node)
    chosen = sample(neighbors(node), sizes[-1], rng)
    below = [
        embed(v, features, neighbors, weights[:-1], sizes[:-1], rng)
        for v in (node, *chosen)
    ]
    around = np.mean(below[1:], axis=0) if len(chosen) else np.zeros_like(below[0])
    return np.maximum(np.concatenate([below[0], around]) @ weights[-1], 0)

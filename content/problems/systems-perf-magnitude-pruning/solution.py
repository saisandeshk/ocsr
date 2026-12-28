import numpy as np


def magnitude_prune(weight: np.ndarray, sparsity: float) -> np.ndarray:
    """A copy in which the smallest weights are 0,
    as many as the share `sparsity` of all, rounded down. Any shape."""
    pruned = weight.copy()
    smallest = np.argsort(np.abs(weight), axis=None, kind="stable")[
        : int(sparsity * weight.size)
    ]
    pruned.flat[smallest] = 0
    return pruned


def prune_together(
    weights: dict[str, np.ndarray], sparsity: float
) -> dict[str, np.ndarray]:
    """The same for several layers at once: the smallest weights of all of them go,
    wherever they are."""
    ends = np.cumsum([w.size for w in weights.values()])
    pruned = magnitude_prune(
        np.concatenate([w.ravel() for w in weights.values()]), sparsity
    )
    parts = np.split(pruned, ends[:-1])
    return {
        name: part.reshape(w.shape) for (name, w), part in zip(weights.items(), parts)
    }

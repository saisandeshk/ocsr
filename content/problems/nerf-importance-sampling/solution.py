import numpy as np


def locate(edges: np.ndarray, weights: np.ndarray, u: np.ndarray) -> np.ndarray:
    """The place on each ray before which the part u of all its weight lies.

    edges: (R, S + 1), weights: (R, S), u: (R, K), from 0 to below 1.
    Returns (R, K).
    """
    empty = weights.sum(axis=1, keepdims=True) == 0
    sums = np.cumsum(np.where(empty, 1.0, weights), axis=1)
    sums = np.column_stack([np.zeros(len(sums)), sums / sums[:, -1:]])
    piece = (sums[:, None, 1:] > u[:, :, None]).argmax(axis=2)
    ray = np.arange(len(u))[:, None]
    begin, end = sums[ray, piece], sums[ray, piece + 1]
    inside = (u - begin) / (end - begin)
    return edges[ray, piece] * (1 - inside) + edges[ray, piece + 1] * inside


def refine(
    edges: np.ndarray, weights: np.ndarray, count: int, rng: np.random.Generator
) -> np.ndarray:
    """The edges of each ray, with count more where the weight is.

    edges: (R, S + 1), weights: (R, S). Returns (R, S + 1 + count), rising.
    """
    u = (np.arange(count) + rng.random((len(edges), count))) / count
    return np.sort(np.column_stack([edges, locate(edges, weights, u)]), axis=1)

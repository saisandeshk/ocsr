import numpy as np


def locate(edges: np.ndarray, weights: np.ndarray, u: np.ndarray) -> np.ndarray:
    """The place on each ray before which the part u of all its weight lies.

    edges: (R, S + 1), weights: (R, S), u: (R, K), from 0 to below 1.
    Returns (R, K).
    """
    ...


def refine(
    edges: np.ndarray, weights: np.ndarray, count: int, rng: np.random.Generator
) -> np.ndarray:
    """The edges of each ray, with count more where the weight is.

    edges: (R, S + 1), weights: (R, S). Returns (R, S + 1 + count), rising.
    """
    ...

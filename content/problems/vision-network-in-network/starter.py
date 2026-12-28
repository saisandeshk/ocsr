import numpy as np

from _load import load_solution

pointwise_conv = load_solution("vision-modern-pointwise-conv").pointwise_conv


def pointwise_mlp(
    x: np.ndarray, layers: list[tuple[np.ndarray, np.ndarray]]
) -> np.ndarray:
    """Every pixel of x, (C, H, W), through the same network of pairs (kernel, bias).

    Returns (K, H, W).
    """
    ...


def global_avg_pool(maps: np.ndarray) -> np.ndarray:
    """The mean of each map, (K,). maps: (K, H, W)."""
    ...


def nin_logits(
    x: np.ndarray, layers: list[tuple[np.ndarray, np.ndarray]]
) -> np.ndarray:
    """The score of each class, (K,), for a picture or its features x, (C, H, W)."""
    ...

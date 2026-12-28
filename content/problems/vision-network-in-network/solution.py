import numpy as np

from _load import load_solution

pointwise_conv = load_solution("vision-modern-pointwise-conv").pointwise_conv


def pointwise_mlp(
    x: np.ndarray, layers: list[tuple[np.ndarray, np.ndarray]]
) -> np.ndarray:
    """Every pixel of x, (C, H, W), through the same network of pairs (kernel, bias).

    Returns (K, H, W).
    """
    for n, (kernel, bias) in enumerate(layers):
        if n > 0:
            x = np.maximum(x, 0)
        x = pointwise_conv(x, kernel) + bias[:, None, None]
    return x


def global_avg_pool(maps: np.ndarray) -> np.ndarray:
    """The mean of each map, (K,). maps: (K, H, W)."""
    return maps.mean(axis=(1, 2))


def nin_logits(
    x: np.ndarray, layers: list[tuple[np.ndarray, np.ndarray]]
) -> np.ndarray:
    """The score of each class, (K,), for a picture or its features x, (C, H, W)."""
    return global_avg_pool(pointwise_mlp(x, layers))

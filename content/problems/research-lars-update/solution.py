import numpy as np


def lars_update(
    w: np.ndarray,
    g: np.ndarray,
    v: np.ndarray,
    lr: float,
    eta: float = 0.001,
    decay: float = 0.0005,
    momentum: float = 0.9,
) -> tuple[np.ndarray, np.ndarray]:
    """The new weights and the new velocity of one layer.

    w, g and v have the same shape, of any kind.
    """
    size, slope = np.linalg.norm(w), np.linalg.norm(g)
    trust = eta * size / (slope + decay * size) if size > 0 and slope > 0 else 1.0
    v = momentum * v + lr * trust * (g + decay * w)
    return w - v, v

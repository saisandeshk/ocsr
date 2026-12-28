import numpy as np


def turn_neighbors(x: np.ndarray, angles: np.ndarray) -> np.ndarray:
    """Turns the pairs (0, 1), (2, 3), ... of each row.

    x: (T, d). angles: (T, d / 2).
    """
    turned = (x[:, 0::2] + 1j * x[:, 1::2]) * np.exp(1j * angles)
    return np.stack([turned.real, turned.imag], axis=-1).reshape(x.shape)


def turn_halves(x: np.ndarray, angles: np.ndarray) -> np.ndarray:
    """Turns the pairs (0, d / 2), (1, d / 2 + 1), ... of each row.

    x: (T, d). angles: (T, d / 2).
    """
    half = x.shape[1] // 2
    turned = (x[:, :half] + 1j * x[:, half:]) * np.exp(1j * angles)
    return np.concatenate([turned.real, turned.imag], axis=1)


def convert(W: np.ndarray, heads: int) -> np.ndarray:
    """The rows of W, (heads * d, D), in the order that turn_halves needs instead
    of turn_neighbors."""
    each = W.reshape(heads, -1, W.shape[1])
    return np.concatenate([each[:, 0::2], each[:, 1::2]], axis=1).reshape(W.shape)

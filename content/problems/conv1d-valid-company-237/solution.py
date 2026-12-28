import numpy as np


def conv1d(x: np.ndarray, w: np.ndarray, stride: int = 1) -> np.ndarray:
    """Each filter at every place where it fits, (F, L).

    x: (C, T), channels and steps. w: (F, C, K).
    """
    F, _, K = w.shape
    if K > x.shape[1]:
        return np.zeros((F, 0))
    windows = np.lib.stride_tricks.sliding_window_view(x, K, axis=1)[:, ::stride]
    return np.einsum("ctk,fck->ft", windows, w)


def find(x: np.ndarray, shape: np.ndarray) -> int:
    """The step at which a shape (K,) fits best into all channels of x (C, T)."""
    w = shape - shape.mean()
    w = w / np.linalg.norm(w)
    return int(np.argmax(conv1d(x, np.tile(w, (1, len(x), 1)))))

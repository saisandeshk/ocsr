import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def apply_rope(
    x: np.ndarray, position: int | list[int], base: float = 10000.0
) -> np.ndarray:
    """Turns neighboring pairs.

    x (d,) with one position, or (T, d) with T of them. Returns the shape of x.
    """
    speed = base ** (-np.arange(0, x.shape[-1], 2) / x.shape[-1])
    angles = np.atleast_1d(position)[:, None] * speed
    a, b, cos, sin = x[..., 0::2], x[..., 1::2], np.cos(angles), np.sin(angles)
    return np.stack([a * cos - b * sin, a * sin + b * cos], axis=-1).reshape(x.shape)


def decode_step(
    x: np.ndarray,
    position: int,
    K: np.ndarray,
    V: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One new word x (d_model,).

    K and V (t, d) hold the turned keys and the values. Returns the output (d,), K, V.
    """
    query, key = apply_rope(x @ W_Q, position), apply_rope(x @ W_K, position)
    K, V = np.vstack([K, key]), np.vstack([V, x @ W_V])
    weights = softmax_last_axis(K @ query / np.sqrt(len(query)))
    return weights @ V, K, V

import numpy as np


def gate(x: np.ndarray, W_t: np.ndarray, b_t: np.ndarray) -> np.ndarray:
    """How much of each number is transformed, between 0 and 1."""
    return 1 / (1 + np.exp(-(x @ W_t.T + b_t)))


def highway_layer(
    x: np.ndarray, W_h: np.ndarray, b_h: np.ndarray, W_t: np.ndarray, b_t: np.ndarray
) -> np.ndarray:
    """A mix of the input and of what tanh makes of it, with a gate for each number.

    x: (N, D). W_h, W_t: (D, D). b_h, b_t: (D,). Returns (N, D).
    """
    t = gate(x, W_t, b_t)
    return t * np.tanh(x @ W_h.T + b_h) + (1 - t) * x


def highway_stack(x: np.ndarray, layers: list[tuple]) -> tuple[np.ndarray, np.ndarray]:
    """The output (N, D) after all layers, and the share of x that has passed
    every gate, (N, D).

    x: (N, D). layers: a tuple (W_h, b_h, W_t, b_t) for each layer.
    """
    share = np.ones(x.shape)
    for W_h, b_h, W_t, b_t in layers:
        share = share * (1 - gate(x, W_t, b_t))
        x = highway_layer(x, W_h, b_h, W_t, b_t)
    return x, share

import numpy as np


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-z))


def gru_cell_forward(
    x: np.ndarray,
    h_prev: np.ndarray,
    weight_ih: np.ndarray,
    weight_hh: np.ndarray,
    bias_ih: np.ndarray,
    bias_hh: np.ndarray,
) -> np.ndarray:
    """The new memory (N, H) after one step.

    x: (N, D). h_prev: (N, H). weight_ih: (3H, D). weight_hh: (3H, H).
    bias_ih, bias_hh: (3H,).
    The three parts of the weights: reset gate, update gate, the new.
    """
    reset_x, update_x, new_x = np.split(x @ weight_ih.T + bias_ih, 3, axis=1)
    reset_h, update_h, new_h = np.split(h_prev @ weight_hh.T + bias_hh, 3, axis=1)
    new = np.tanh(new_x + sigmoid(reset_x + reset_h) * new_h)
    keep = sigmoid(update_x + update_h)
    return keep * h_prev + (1 - keep) * new

import numpy as np


def rnn_cell_forward(
    x: np.ndarray,
    h_prev: np.ndarray,
    weight_ih: np.ndarray,
    weight_hh: np.ndarray,
    bias_ih: np.ndarray,
    bias_hh: np.ndarray,
) -> np.ndarray:
    """The new memory (N, H) after one step.

    x: (N, D). h_prev: (N, H). weight_ih: (H, D). weight_hh: (H, H).
    bias_ih, bias_hh: (H,).
    """
    return np.tanh(x @ weight_ih.T + bias_ih + h_prev @ weight_hh.T + bias_hh)

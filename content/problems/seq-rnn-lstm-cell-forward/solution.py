import numpy as np


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-z))


def lstm_cell_forward(
    x: np.ndarray,
    h_prev: np.ndarray,
    c_prev: np.ndarray,
    weight_ih: np.ndarray,
    weight_hh: np.ndarray,
    bias_ih: np.ndarray,
    bias_hh: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """The new hidden state and the new cell state, both (N, H), after one step.

    x: (N, D). h_prev, c_prev: (N, H). weight_ih: (4H, D). weight_hh: (4H, H).
    bias_ih, bias_hh: (4H,).
    The four parts of the weights: input gate, forget gate, candidate, output gate.
    """
    parts = x @ weight_ih.T + bias_ih + h_prev @ weight_hh.T + bias_hh
    write, keep, new, show = np.split(parts, 4, axis=1)
    c = sigmoid(keep) * c_prev + sigmoid(write) * np.tanh(new)
    return sigmoid(show) * np.tanh(c), c

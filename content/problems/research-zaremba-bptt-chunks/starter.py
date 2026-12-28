import numpy as np

from _load import load_solution

rnn_cell_forward = load_solution("seq-rnn-cell-forward").rnn_cell_forward
rnn_backward = load_solution("seq-rnn-cell-backward").rnn_backward


def train_in_chunks(
    xs: np.ndarray,
    targets: np.ndarray,
    weights: tuple,
    length: int,
    lr: float,
    carry: bool = True,
) -> tuple[tuple, np.ndarray]:
    """One pass through a long sequence with a step of training per piece:
    the new weights and the loss of each piece.

    xs: (T, N, D). targets: (T, N).
    weights: weight_ih (H, D), weight_hh (H, H), bias (H,) and c (H,).
    """
    ...

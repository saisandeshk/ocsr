import numpy as np

from _load import load_solution

rnn_cell_forward = load_solution("seq-rnn-cell-forward").rnn_cell_forward


def bidirectional_rnn(
    xs: np.ndarray, lengths: np.ndarray, forward: tuple, backward: tuple
) -> np.ndarray:
    """The memories from the left and from the right for each step, (T, N, 2H),
    and 0 behind the end of a sentence.

    xs: (T, N, D). lengths: (N,).
    forward, backward: (weight_ih, weight_hh, bias_ih, bias_hh) for each direction.
    """
    ...

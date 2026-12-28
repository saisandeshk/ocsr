from collections.abc import Iterable

import numpy as np

from _load import load_solution

rnn_cell_forward = load_solution("seq-rnn-cell-forward").rnn_cell_forward


def read(
    xs: np.ndarray, lengths: np.ndarray, weights: tuple, steps: Iterable[int]
) -> np.ndarray:
    """The memory at each step (T, N, H), read in the given order of steps,
    and 0 in the filler."""
    T, N, _ = xs.shape
    h = np.zeros((N, len(weights[1])))
    out = np.zeros((T, *h.shape))
    for t in steps:
        h = np.where((t < lengths)[:, None], rnn_cell_forward(xs[t], h, *weights), 0)
        out[t] = h
    return out


def bidirectional_rnn(
    xs: np.ndarray, lengths: np.ndarray, forward: tuple, backward: tuple
) -> np.ndarray:
    """The memories from the left and from the right for each step, (T, N, 2H),
    and 0 behind the end of a sentence.

    xs: (T, N, D). lengths: (N,).
    forward, backward: (weight_ih, weight_hh, bias_ih, bias_hh) for each direction.
    """
    steps = range(len(xs))
    return np.concatenate(
        [
            read(xs, lengths, forward, steps),
            read(xs, lengths, backward, reversed(steps)),
        ],
        axis=2,
    )

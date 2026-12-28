import numpy as np

from _load import load_solution

bidirectional_rnn = load_solution("seq-rnn-bidirectional").bidirectional_rnn


def halve(xs: np.ndarray, lengths: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each pair of steps side by side, (ceil(T / 2), N, 2D), and the new lengths.

    xs: (T, N, D). lengths: (N,).
    """
    ...


def listen(
    xs: np.ndarray, lengths: np.ndarray, layers: list[tuple]
) -> tuple[np.ndarray, np.ndarray]:
    """The output of the last layer of a pyramid, and its lengths (N,).

    xs: (T, N, D). layers: (forward, backward) for each,
    the weights that bidirectional_rnn takes.
    """
    ...

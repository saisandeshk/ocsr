import numpy as np

from _load import load_solution

bidirectional_rnn = load_solution("seq-rnn-bidirectional").bidirectional_rnn


def halve(xs: np.ndarray, lengths: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each pair of steps side by side, (ceil(T / 2), N, 2D), and the new lengths.

    xs: (T, N, D). lengths: (N,).
    """
    T, N, D = xs.shape
    clean = np.zeros((T + T % 2, N, D))
    clean[:T] = np.where((np.arange(T)[:, None] < lengths)[:, :, None], xs, 0)
    return np.concatenate([clean[0::2], clean[1::2]], axis=2), (lengths + 1) // 2


def listen(
    xs: np.ndarray, lengths: np.ndarray, layers: list[tuple]
) -> tuple[np.ndarray, np.ndarray]:
    """The output of the last layer of a pyramid, and its lengths (N,).

    xs: (T, N, D). layers: (forward, backward) for each,
    the weights that bidirectional_rnn takes.
    """
    for i, (forward, backward) in enumerate(layers):
        if i > 0:
            xs, lengths = halve(xs, lengths)
        xs = bidirectional_rnn(xs, lengths, forward, backward)
    return xs, lengths

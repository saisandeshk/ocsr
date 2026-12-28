import numpy as np

from _load import load_solution

rnn_cell_forward = load_solution("seq-rnn-cell-forward").rnn_cell_forward


def drop(x: np.ndarray, p: float, rng: np.random.Generator) -> np.ndarray:
    """x with each number set to 0 with the probability p,
    and the others divided by 1 - p."""
    return x * (rng.random(x.shape) >= p) / (1 - p)


def stacked_rnn(
    xs: np.ndarray, layers: list[tuple], p: float, rng: np.random.Generator
) -> np.ndarray:
    """The outputs (T, N, H) of recurrent layers on top of each other,
    with dropout on what goes up.

    xs: (T, N, D). layers: (weight_ih, weight_hh, bias_ih, bias_hh) for each,
    from the bottom to the top.
    """
    hs = [np.zeros((xs.shape[1], len(weight_hh))) for _, weight_hh, _, _ in layers]
    out = []
    for x in xs:
        up = drop(x, p, rng)
        for i, weights in enumerate(layers):
            hs[i] = rnn_cell_forward(up, hs[i], *weights)
            up = drop(hs[i], p, rng)
        out.append(up)
    return np.array(out)

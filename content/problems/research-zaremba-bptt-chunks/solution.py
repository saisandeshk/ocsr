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
    weight_ih, weight_hh, bias, c = weights
    empty = np.zeros((xs.shape[1], len(c)))
    h, losses = empty, []
    for start in range(0, len(xs), length):
        piece = xs[start : start + length]
        hs = [h if carry else empty]
        for x in piece:
            hs.append(rnn_cell_forward(x, hs[-1], weight_ih, weight_hh, bias, 0))
        h, hs = hs[-1], np.array(hs)

        error = hs[1:] @ c - targets[start : start + length]
        losses.append(np.mean(error**2))
        slope = 2 * error / error.size
        grad_ih, grad_hh, grad_bias = rnn_backward(
            piece, hs, slope[:, :, None] * c, weight_ih, weight_hh
        )
        grad_c = np.einsum("tn,tnh->h", slope, hs[1:])
        weight_ih, weight_hh = weight_ih - lr * grad_ih, weight_hh - lr * grad_hh
        bias, c = bias - lr * grad_bias, c - lr * grad_c
    return (weight_ih, weight_hh, bias, c), np.array(losses)

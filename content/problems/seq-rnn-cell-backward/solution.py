import numpy as np


def rnn_cell_backward(
    grad_h: np.ndarray,
    h_next: np.ndarray,
    x: np.ndarray,
    h_prev: np.ndarray,
    weight_ih: np.ndarray,
    weight_hh: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """The gradients for x (N, D), h_prev (N, H), weight_ih (H, D),
    weight_hh (H, H) and both biases (H,).

    grad_h: (N, H), the gradient for the new memory h_next (N, H) of this step.
    """
    grad_z = grad_h * (1 - h_next**2)
    bias = grad_z.sum(axis=0)
    return (
        grad_z @ weight_ih,
        grad_z @ weight_hh,
        grad_z.T @ x,
        grad_z.T @ h_prev,
        bias,
        bias.copy(),
    )


def rnn_backward(
    xs: np.ndarray,
    hs: np.ndarray,
    grads: np.ndarray,
    weight_ih: np.ndarray,
    weight_hh: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The gradients for weight_ih (H, D), weight_hh (H, H) and a bias (H,),
    summed over all steps.

    xs: (T, N, D). hs: (T + 1, N, H), with the start first.
    grads: (T, N, H), from the output at each step.
    """
    later = np.zeros(hs[0].shape)
    total_ih, total_hh, total_bias = (
        np.zeros(weight_ih.shape),
        np.zeros(weight_hh.shape),
        np.zeros(len(weight_hh)),
    )
    for t in reversed(range(len(xs))):
        _, later, grad_ih, grad_hh, bias, _ = rnn_cell_backward(
            later + grads[t], hs[t + 1], xs[t], hs[t], weight_ih, weight_hh
        )
        total_ih, total_hh, total_bias = (
            total_ih + grad_ih,
            total_hh + grad_hh,
            total_bias + bias,
        )
    return total_ih, total_hh, total_bias

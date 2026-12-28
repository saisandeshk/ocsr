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
    ...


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
    ...

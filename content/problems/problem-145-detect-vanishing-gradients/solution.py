from collections.abc import Callable

import numpy as np

Fn = Callable[[np.ndarray], np.ndarray]


def layer_gradients(
    weights: list[np.ndarray], X: np.ndarray, grad_out: np.ndarray, act: Fn, slope: Fn
) -> list[float]:
    """The norm of the gradient of each weight matrix, first layer first,
    for h = act(h @ W), layer by layer.

    weights[l]: (D_l, D_l+1). X: (N, D_0).
    grad_out: the gradient of the loss at the last output, (N, D_L).
    """
    inputs, sums, h = [], [], X
    for W in weights:
        inputs.append(h)
        sums.append(h @ W)
        h = act(sums[-1])
    norms, G = [], grad_out
    for W, h, z in zip(reversed(weights), reversed(inputs), reversed(sums)):
        delta = G * slope(z)
        norms.append(float(np.linalg.norm(h.T @ delta)))
        G = delta @ W.T
    return norms[::-1]

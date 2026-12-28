import numpy as np


def causal_conv(x: np.ndarray, w: np.ndarray, dilation: int = 1) -> np.ndarray:
    """out[t] = sum over j of w[j] * x[t - dilation * j],
    with zeros before the beginning. x: (N, T). w: (K,)."""
    T = x.shape[1]
    out = np.zeros(x.shape)
    for j, weight in enumerate(w):
        shift = dilation * j
        if shift < T:
            out[:, shift:] += weight * x[:, : T - shift]
    return out


def reach(kernel: int, dilations: list[int]) -> int:
    """How many input values one output value of a stack of causal layers depends on."""
    return 1 + (kernel - 1) * sum(dilations)

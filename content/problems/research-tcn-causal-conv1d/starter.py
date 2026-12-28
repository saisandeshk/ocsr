import numpy as np


def causal_conv(x: np.ndarray, w: np.ndarray, dilation: int = 1) -> np.ndarray:
    """out[t] = sum over j of w[j] * x[t - dilation * j],
    with zeros before the beginning. x: (N, T). w: (K,)."""
    ...


def reach(kernel: int, dilations: list[int]) -> int:
    """How many input values one output value of a stack of causal layers depends on."""
    ...

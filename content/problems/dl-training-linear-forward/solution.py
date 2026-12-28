import numpy as np


def linear_forward(
    x: np.ndarray, weight: np.ndarray, bias: np.ndarray | None
) -> np.ndarray:
    """A linear layer on the last axis of x.

    x: (..., in_features). weight: (out_features, in_features).
    bias: (out_features,) or None.
    The result: (..., out_features).
    """
    y = x @ weight.T
    return y if bias is None else y + bias

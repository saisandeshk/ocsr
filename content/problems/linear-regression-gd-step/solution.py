import numpy as np


def gd_step(
    weight: np.ndarray,
    bias: np.ndarray | None,
    grad_weight: np.ndarray,
    grad_bias: np.ndarray | None,
    lr: float,
) -> tuple[np.ndarray, np.ndarray | None]:
    """The weights and the bias after one step against their gradients,
    as new arrays."""
    return weight - lr * grad_weight, None if bias is None else bias - lr * grad_bias

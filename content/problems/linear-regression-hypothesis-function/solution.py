import numpy as np


def linear(
    input: np.ndarray, weight: np.ndarray, bias: np.ndarray | None = None
) -> np.ndarray:
    """Weighted sums of the features, plus a constant. Returns (N, K).

    input: (N, D). weight: (K, D). bias: (K,) or None.
    """
    output = input @ weight.T
    return output if bias is None else output + bias

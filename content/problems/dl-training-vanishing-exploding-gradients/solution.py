import numpy as np


def gradient_sizes(weights: list[np.ndarray], x: np.ndarray) -> np.ndarray:
    """The lengths of the gradients at h_0, ..., h_L, (L + 1,),
    for the sum of the outputs.
    weights: L matrices, (D_l, D_{l-1}), x: (D_0,)."""
    hidden = [x]
    for W in weights:
        hidden.append(np.tanh(W @ hidden[-1]))
    g = np.ones(len(hidden[-1]))
    sizes = [np.linalg.norm(g)]
    for W, h in zip(reversed(weights), reversed(hidden)):
        g = W.T @ (g * (1 - h**2))
        sizes.append(np.linalg.norm(g))
    return np.array(sizes[::-1])

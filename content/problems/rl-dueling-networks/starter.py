import numpy as np


def dueling(V: np.ndarray, A: np.ndarray) -> np.ndarray:
    """The values of all actions, (B, K), from the values of the states (B, 1)
    and the advantages (B, K)."""
    ...


def dueling_backward(g: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The gradients of V, (B, 1), and A, (B, K),
    from the gradient g of the values of the actions, (B, K)."""
    ...

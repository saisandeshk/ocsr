import numpy as np


def compute_global_norm(grads: list[np.ndarray]) -> float:
    """The length of all gradients together, as if they were one long vector."""
    ...


def clip_grad_norm(grads: list[np.ndarray], max_norm: float) -> list[np.ndarray]:
    """The gradients, all shortened by one factor if they are longer than max_norm
    together. New arrays."""
    ...

import numpy as np


def compute_global_norm(grads: list[np.ndarray]) -> float:
    """The length of all gradients together, as if they were one long vector."""
    return float(np.sqrt(sum(np.sum(np.square(g)) for g in grads)))


def clip_grad_norm(grads: list[np.ndarray], max_norm: float) -> list[np.ndarray]:
    """The gradients, all shortened by one factor if they are longer than max_norm
    together. New arrays."""
    factor = min(1.0, max_norm / (compute_global_norm(grads) + 1e-6))
    return [g * factor for g in grads]

import numpy as np


def sgd_momentum_step(
    params: list[np.ndarray],
    grads: list[np.ndarray],
    velocities: list[np.ndarray],
    lr: float,
    momentum: float = 0.9,
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """One step with momentum, for every array. Returns (new_params, new_velocities)."""
    ...

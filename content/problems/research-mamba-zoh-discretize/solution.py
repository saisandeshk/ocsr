import numpy as np


def zoh_discretize(
    A: np.ndarray, B: np.ndarray, delta: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """What dh/dt = A h + B x does while x is held for the time delta:
    h_new = A_bar h + B_bar x.

    The arguments are numbers or arrays that broadcast with each other.
    Returns A_bar, B_bar.
    """
    z = np.multiply(delta, A)
    phi = np.where(
        z == 0, 1, np.expm1(z) / np.where(z == 0, 1, z)
    )  # (e^z - 1) / z, and 1 at z = 0
    return np.exp(z), phi * delta * B

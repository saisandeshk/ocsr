import numpy as np


def zoh_discretize(
    A: np.ndarray, B: np.ndarray, delta: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """What dh/dt = A h + B x does while x is held for the time delta:
    h_new = A_bar h + B_bar x.

    The arguments are numbers or arrays that broadcast with each other.
    Returns A_bar, B_bar.
    """
    ...

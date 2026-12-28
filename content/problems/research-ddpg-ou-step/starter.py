import numpy as np


def wander(z: np.ndarray, theta: float, sigma: float, dt: float) -> np.ndarray:
    """Noise, (T,), that is pulled back to 0 and pushed on by the random
    numbers z, (T,)."""
    ...


def sigma_for(spread: float, theta: float, dt: float) -> float:
    """The sigma with which the noise has this standard deviation in the long run."""
    ...


def memory(theta: float, dt: float) -> float:
    """After how many steps the correlation of the noise with itself has
    fallen to 1 / e."""
    ...

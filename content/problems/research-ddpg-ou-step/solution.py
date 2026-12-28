import numpy as np


def wander(z: np.ndarray, theta: float, sigma: float, dt: float) -> np.ndarray:
    """Noise, (T,), that is pulled back to 0 and pushed on by the random
    numbers z, (T,)."""
    x, places = 0.0, np.empty(len(z))
    for t, push in enumerate(z):
        x = x - theta * x * dt + sigma * np.sqrt(dt) * push
        places[t] = x
    return places


def sigma_for(spread: float, theta: float, dt: float) -> float:
    """The sigma with which the noise has this standard deviation in the long run."""
    return float(spread * np.sqrt((1 - (1 - theta * dt) ** 2) / dt))


def memory(theta: float, dt: float) -> float:
    """After how many steps the correlation of the noise with itself has
    fallen to 1 / e."""
    return float(-1 / np.log(1 - theta * dt))

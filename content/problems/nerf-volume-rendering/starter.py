import numpy as np


def weights(density: np.ndarray, edges: np.ndarray) -> np.ndarray:
    """How much of what the eye sees comes from each piece of a ray.

    density: (R, S), edges: (R, S + 1), rising. Returns (R, S).
    """
    ...


def render(
    density: np.ndarray, color: np.ndarray, edges: np.ndarray, background: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The color and the mean depth of each ray.

    density: (R, S), color: (R, S, 3), edges: (R, S + 1), background: (3,).
    Returns (R, 3) and (R,).
    """
    ...

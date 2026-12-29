import numpy as np


def draw(
    means: np.ndarray,
    covs: np.ndarray,
    colors: np.ndarray,
    opacity: np.ndarray,
    depth: np.ndarray,
    shape: tuple[int, int],
    background: np.ndarray,
) -> np.ndarray:
    """A picture (H, W, 3) of flat, soft spots, the nearest one in front.

    means: (N, 2) and covs: (N, 2, 2) in pixels, colors: (N, 3), opacity: (N,),
    depth: (N,), shape: (H, W), background: (3,).
    """
    ...

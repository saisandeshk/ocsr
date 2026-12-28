from collections.abc import Callable

import numpy as np


def measured_init(
    X: np.ndarray,
    widths: list[int],
    act: Callable[[np.ndarray], np.ndarray],
    rng: np.random.Generator,
    target: float = 1.0,
) -> tuple[list[np.ndarray], list[float]]:
    """Weights for a chain of layers, scaled so that h @ W has this standard deviation,
    and that of each output.

    X: (N, D).
    The weights have the shapes (D, widths[0]), (widths[0], widths[1]), and so on.
    """
    ...

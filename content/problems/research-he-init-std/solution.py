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
    weights, spread, h = [], [], X
    for width in widths:
        W = rng.normal(size=(h.shape[1], width))
        z = h @ W
        size = z.std()
        if size == 0:
            raise ValueError(f"layer {len(weights)} gets nothing that scatters")
        weights.append(W * target / size)
        h = act(z * target / size)
        spread.append(float(h.std()))
    return weights, spread

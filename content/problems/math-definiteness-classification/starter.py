import numpy as np


def kind_of_point(H: np.ndarray, tolerance: float = 1e-10) -> str:
    """What a point with gradient 0 is, from its second derivatives H, (N, N): valley,
    peak, saddle or unclear."""
    ...


def way_down(H: np.ndarray, tolerance: float = 1e-10) -> np.ndarray | None:
    """The direction of length 1, (N,), in which it goes down most steeply.

    None if there is none.
    """
    ...

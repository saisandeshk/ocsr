import numpy as np


def kind_of_point(H: np.ndarray, tolerance: float = 1e-10) -> str:
    """What a point with gradient 0 is, from its second derivatives H, (N, N): valley,
    peak, saddle or unclear."""
    curvature = np.linalg.eigvalsh(H)
    if curvature[0] > tolerance:
        return "valley"
    if curvature[-1] < -tolerance:
        return "peak"
    return (
        "saddle"
        if curvature[0] < -tolerance and curvature[-1] > tolerance
        else "unclear"
    )


def way_down(H: np.ndarray, tolerance: float = 1e-10) -> np.ndarray | None:
    """The direction of length 1, (N,), in which it goes down most steeply.

    None if there is none.
    """
    curvature, directions = np.linalg.eigh(H)
    if curvature[0] >= -tolerance:
        return None
    v = directions[:, 0]
    return v * np.sign(v[np.abs(v).argmax()])

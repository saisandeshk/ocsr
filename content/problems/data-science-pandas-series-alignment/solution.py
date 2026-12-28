import numpy as np


def align(
    a: dict[str, float], b: dict[str, float]
) -> tuple[list[str], np.ndarray, np.ndarray]:
    """All labels of both, sorted, and the numbers of a and of b in this order,
    with nan for a missing one."""
    labels = sorted(a.keys() | b.keys())
    x, y = (
        np.array([side.get(label, np.nan) for label in labels], dtype=float)
        for side in (a, b)
    )
    return labels, x, y

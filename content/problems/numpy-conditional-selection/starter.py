import numpy as np


def forward_fill(x: np.ndarray, limit: int | None = None) -> np.ndarray:
    """Each nan replaced by the last number before it, carried on at most limit places.

    x: (N,). Returns (N,).
    """
    ...

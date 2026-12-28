import numpy as np


def nt_xent(Z: np.ndarray, temperature: float = 0.5) -> float:
    """The mean loss of finding the partner of each view.

    Z: (2N, D), rows 2k and 2k + 1 belong together.
    """
    ...


def found(Z: np.ndarray) -> float:
    """The share of rows of Z, (2N, D), whose most similar other row
    is their partner."""
    ...

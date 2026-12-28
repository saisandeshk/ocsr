from statistics import NormalDist

import numpy as np


def against_bell(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The places that the values x, (N,), would have in a standard bell, (N,),
    and the sorted values, (N,)."""
    ...


def line(z: np.ndarray, values: np.ndarray) -> tuple[float, float]:
    """Middle and spread of the line through the quartiles of z, (N,),
    and values, (N,)."""
    ...

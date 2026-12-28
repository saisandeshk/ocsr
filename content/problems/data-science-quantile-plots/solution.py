from statistics import NormalDist

import numpy as np


def against_bell(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The places that the values x, (N,), would have in a standard bell, (N,),
    and the sorted values, (N,)."""
    shares = (np.arange(len(x)) + 0.5) / len(x)
    return np.array([NormalDist().inv_cdf(p) for p in shares]), np.sort(x)


def line(z: np.ndarray, values: np.ndarray) -> tuple[float, float]:
    """Middle and spread of the line through the quartiles of z, (N,),
    and values, (N,)."""
    (z1, z3), (v1, v3) = np.percentile(z, [25, 75]), np.percentile(values, [25, 75])
    spread = (v3 - v1) / (z3 - z1)
    return float(v1 - spread * z1), float(spread)

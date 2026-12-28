import numpy as np


def psi(reference: np.ndarray, live: np.ndarray, bins: int = 10) -> float:
    """The population stability index of live against reference,
    with bins that hold equal shares of reference."""
    ...


def chance_limit(
    reference: np.ndarray,
    rows: int,
    rng: np.random.Generator,
    runs: int = 200,
    bins: int = 10,
) -> float:
    """The PSI that 95 % of the windows with this many rows stay below
    if nothing has changed."""
    ...

import numpy as np


def psi(reference: np.ndarray, live: np.ndarray, bins: int = 10) -> float:
    """The population stability index of live against reference,
    with bins that hold equal shares of reference."""
    edges = np.quantile(reference, np.arange(1, bins) / bins)

    def shares(values: np.ndarray) -> np.ndarray:
        counts = (
            np.bincount(np.searchsorted(edges, values, side="right"), minlength=bins)
            + 0.5
        )
        return counts / counts.sum()

    p, q = shares(reference), shares(live)
    return float(np.sum((q - p) * np.log(q / p)))


def chance_limit(
    reference: np.ndarray,
    rows: int,
    rng: np.random.Generator,
    runs: int = 200,
    bins: int = 10,
) -> float:
    """The PSI that 95 % of the windows with this many rows stay below
    if nothing has changed."""
    results = [psi(reference, rng.choice(reference, rows), bins) for _ in range(runs)]
    return float(np.quantile(results, 0.95))

import numpy as np

from _load import load_solution

magnitude_prune = load_solution("systems-perf-magnitude-pruning").magnitude_prune


def cubic_sparsity(step: int, steps: int, target: float) -> float:
    """The share of the weights that are 0 after this step, for step = 1, …, steps."""
    ...


def prune_gradually(
    X: np.ndarray, y: np.ndarray, target: float, steps: int
) -> np.ndarray:
    """The weights, (D,), after so many rounds of pruning and learning again.

    X: (N, D), y: (N,).
    """
    ...


# Ready to use:


def fit(X: np.ndarray, y: np.ndarray, keep: np.ndarray) -> np.ndarray:
    """Learns again: the best weights, (D,), of which only those in `keep`, (D,)
    of bool, may differ from 0."""
    weight = np.zeros(X.shape[1])
    weight[keep] = np.linalg.lstsq(X[:, keep], y, rcond=None)[0]
    return weight

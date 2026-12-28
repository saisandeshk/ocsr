from collections.abc import Callable

import numpy as np


def patch_rows(clean: np.ndarray, corrupt: np.ndarray, rows: list[int]) -> np.ndarray:
    """The corrupt activations with some rows from the clean ones. Both (T, d)."""
    patched = corrupt.copy()
    patched[rows] = clean[rows]
    return patched


def recovery(
    clean_metric: float, corrupt_metric: float, patched_metric: float
) -> float:
    """How much of the way from the corrupt to the clean result
    the patch has made up."""
    if clean_metric == corrupt_metric:
        raise ValueError(
            "both runs give the same result, so there is nothing to recover"
        )
    return float((patched_metric - corrupt_metric) / (clean_metric - corrupt_metric))


def patching_scan(
    model: Callable[[np.ndarray], float], clean: np.ndarray, corrupt: np.ndarray
) -> np.ndarray:
    """The recovery for every position patched by itself.

    clean and corrupt (T, d). Returns (T,).
    """
    m_clean, m_corrupt = model(clean), model(corrupt)
    return np.array(
        [
            recovery(m_clean, m_corrupt, model(patch_rows(clean, corrupt, [t])))
            for t in range(len(clean))
        ]
    )

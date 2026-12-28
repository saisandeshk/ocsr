from collections.abc import Callable

import numpy as np


def patch_rows(clean: np.ndarray, corrupt: np.ndarray, rows: list[int]) -> np.ndarray:
    """The corrupt activations with some rows from the clean ones. Both (T, d)."""
    ...


def recovery(
    clean_metric: float, corrupt_metric: float, patched_metric: float
) -> float:
    """How much of the way from the corrupt to the clean result
    the patch has made up."""
    ...


def patching_scan(
    model: Callable[[np.ndarray], float], clean: np.ndarray, corrupt: np.ndarray
) -> np.ndarray:
    """The recovery for every position patched by itself.

    clean and corrupt (T, d). Returns (T,).
    """
    ...

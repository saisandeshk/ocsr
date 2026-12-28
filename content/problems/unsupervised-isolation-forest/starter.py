import math

import numpy as np


def expected_cuts(n: int) -> float:
    """How many random cuts it takes on average to isolate a point among n.

    This one is ready.
    """
    return 2 * (math.log(n - 1) + 0.5772156649) - 2 * (n - 1) / n if n > 1 else 0.0


def build_isolation_tree(
    input: np.ndarray, max_depth: int, rng: np.random.Generator
) -> dict:
    """{"leaf": True, "size"} or {"leaf": False, "feature", "threshold", "left",
    "right"}. input: (N, D)."""
    ...


def path_length(tree: dict, x: np.ndarray) -> float:
    """The number of questions until the row x is in its leaf,
    and what is expected for the rows left there."""
    ...


def anomaly_scores(
    forest: list[dict], input: np.ndarray, sample_size: int
) -> np.ndarray:
    """A score for each row: 0.5 is average, and near 1 is strange.

    input: (M, D). Returns (M,).
    """
    ...

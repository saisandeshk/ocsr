import numpy as np

from _load import load_solution

information_gain = load_solution("decision-trees-information-gain").information_gain


def build_histogram(values: np.ndarray, n_bins: int) -> np.ndarray:
    """The n_bins + 1 borders of bins of equal width,
    from the smallest to the largest of values, (N,)."""
    ...


def find_best_split_histogram(
    input: np.ndarray, labels: np.ndarray, n_bins: int
) -> tuple[int, float, float] | None:
    """The best question "feature <= border", as (feature, threshold, gain), or None.

    input: (N, D). labels: (N,).
    """
    ...

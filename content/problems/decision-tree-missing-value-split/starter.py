import numpy as np

from _load import load_solution

information_gain = load_solution("decision-trees-information-gain").information_gain


def split_with_gaps(
    x: np.ndarray, labels: np.ndarray
) -> tuple[float, bool, float] | None:
    """The question "at most the threshold?" that gains most,
    as (threshold, gaps_left, gain), or None. Both (N,)."""
    ...


def goes_left(x: np.ndarray, threshold: float, gaps_left: bool) -> np.ndarray:
    """Which values go left, (M,) of bool. nan goes left if gaps_left is true."""
    ...

import numpy as np

from _load import load_solution

information_gain = load_solution("decision-trees-information-gain").information_gain


def split_with_gaps(
    x: np.ndarray, labels: np.ndarray
) -> tuple[float, bool, float] | None:
    """The question "at most the threshold?" that gains most,
    as (threshold, gaps_left, gain), or None. Both (N,)."""
    gaps = np.isnan(x)
    values = np.unique(x[~gaps])
    questions = [
        (t, side) for t in (values[:-1] + values[1:]) / 2 for side in (True, False)
    ]
    if gaps.any():
        questions.append((np.inf, False))
    best, most = None, 0.0
    for threshold, gaps_left in questions:
        left = goes_left(x, threshold, gaps_left)
        gain = information_gain(labels, labels[left], labels[~left])
        if gain > most + 1e-12:
            best, most = (float(threshold), gaps_left, float(gain)), gain
    return best


def goes_left(x: np.ndarray, threshold: float, gaps_left: bool) -> np.ndarray:
    """Which values go left, (M,) of bool. nan goes left if gaps_left is true."""
    return (x <= threshold) | (np.isnan(x) & gaps_left)

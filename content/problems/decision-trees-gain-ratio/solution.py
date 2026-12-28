import numpy as np


def _entropy(values: np.ndarray) -> float:
    """The entropy of the values in bits."""
    p = np.unique(values, return_counts=True)[1] / len(values)
    return float(-(p * np.log2(p)).sum())


def gain_and_ratio(column: np.ndarray, labels: np.ndarray) -> tuple[float, float]:
    """How much the values of a column tell about the labels, in bits,
    and how much per bit of the column. Both (N,)."""
    values, counts = np.unique(column, return_counts=True)
    if len(values) == 1:
        return 0.0, 0.0
    after = sum(
        n / len(column) * _entropy(labels[column == v]) for v, n in zip(values, counts)
    )
    gain = float(_entropy(labels) - after)
    return gain, gain / _entropy(column)


def choose(table: dict[str, np.ndarray], labels: np.ndarray) -> str:
    """The column with the largest ratio among those whose gain is at least
    the mean gain."""
    both = {name: gain_and_ratio(column, labels) for name, column in table.items()}
    mean = sum(gain for gain, _ in both.values()) / len(both)
    good = [name for name, (gain, _) in both.items() if gain >= mean - 1e-12]
    return max(good, key=lambda name: both[name][1])

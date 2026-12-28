import numpy as np

from _load import load_solution

sigmoid = load_solution("dl-activation-sigmoid").sigmoid_forward


def train_linear_probe(
    X: np.ndarray, y: np.ndarray, steps: int, lr: float, l2: float
) -> tuple[np.ndarray, float]:
    """Logistic regression from zeros with plain gradient steps.

    X (N, d), y (N,). Returns w (d,) and b.
    """
    ...


def probe_accuracy(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float) -> float:
    """The share of rows for which the probe is right."""
    ...


def probe_layers(
    acts: np.ndarray, y: np.ndarray, n_train: int, steps: int, lr: float, l2: float
) -> np.ndarray:
    """One probe per layer, trained on the first examples and measured on the rest.

    acts (L, N, d). Returns (L,).
    """
    ...

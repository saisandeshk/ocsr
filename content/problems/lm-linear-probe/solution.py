import numpy as np

from _load import load_solution

sigmoid = load_solution("dl-activation-sigmoid").sigmoid_forward


def train_linear_probe(
    X: np.ndarray, y: np.ndarray, steps: int, lr: float, l2: float
) -> tuple[np.ndarray, float]:
    """Logistic regression from zeros with plain gradient steps.

    X (N, d), y (N,). Returns w (d,) and b.
    """
    w, b = np.zeros(X.shape[1]), 0.0
    for _ in range(steps):
        error = sigmoid(X @ w + b) - y
        w, b = w - lr * (X.T @ error / len(X) + l2 * w), b - lr * error.mean()
    return w, float(b)


def probe_accuracy(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float) -> float:
    """The share of rows for which the probe is right."""
    return float(np.mean((X @ w + b > 0) == (y == 1)))


def probe_layers(
    acts: np.ndarray, y: np.ndarray, n_train: int, steps: int, lr: float, l2: float
) -> np.ndarray:
    """One probe per layer, trained on the first examples and measured on the rest.

    acts (L, N, d). Returns (L,).
    """
    accuracies = []
    for X in acts:
        w, b = train_linear_probe(X[:n_train], y[:n_train], steps, lr, l2)
        accuracies.append(probe_accuracy(X[n_train:], y[n_train:], w, b))
    return np.array(accuracies)

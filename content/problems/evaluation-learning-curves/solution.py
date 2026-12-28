from collections.abc import Callable

import numpy as np

Predict = Callable[[np.ndarray], np.ndarray]


def learning_curve(
    fit: Callable[[np.ndarray, np.ndarray], Predict],
    X: np.ndarray,
    y: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    sizes: list[int],
) -> tuple[np.ndarray, np.ndarray]:
    """The mean squared errors on the training rows and on the validation rows,
    one of each per size."""
    train, val = [], []
    for n in sizes:
        predict = fit(X[:n], y[:n])
        train.append(np.mean((predict(X[:n]) - y[:n]) ** 2))
        val.append(np.mean((predict(X_val) - y_val) ** 2))
    return np.array(train), np.array(val)


# Ready to use:


def polynomial(degree: int) -> Callable[[np.ndarray, np.ndarray], Predict]:
    """A fit that draws the best polynomial of this degree through points
    with 0 <= x <= 1."""
    return lambda x, y: np.polynomial.Polynomial.fit(x, y, degree, domain=[0, 1])

from collections.abc import Callable

import numpy as np


def fit_polynomial(x: np.ndarray, y: np.ndarray, degree: int) -> np.ndarray:
    """The coefficients, (degree + 1,), of the polynomial that fits best,
    beginning with the constant."""
    return np.linalg.lstsq(np.vander(x, degree + 1, increasing=True), y, rcond=None)[0]


def predict_polynomial(coefficients: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The values of this polynomial at x, (M,)."""
    return np.vander(x, len(coefficients), increasing=True) @ coefficients


def many_predictions(
    truth: Callable[[np.ndarray], np.ndarray],
    x: np.ndarray,
    noise: float,
    degree: int,
    x_new: np.ndarray,
    repeats: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """What models from many noisy training sets say at x_new, (M,).

    x: (N,). Returns (repeats, M).
    """
    ...


def bias_variance_decomposition(
    predictions: np.ndarray, targets: np.ndarray
) -> tuple[float, float, float]:
    """The squared bias, the variance and their sum.

    predictions: (R, M), targets: (M,), the truth without noise.
    """
    ...

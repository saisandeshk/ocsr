import numpy as np


def skewness(x: np.ndarray) -> float:
    """How lopsided the values x, (N,), are: 0 if symmetric,
    positive with a tail to the right."""
    ...


def predict(z: np.ndarray, train_z: np.ndarray, train_y: np.ndarray) -> np.ndarray:
    """Predictions of the mean, (M,), from predicted logarithms, (M,),
    corrected with the training data, (N,)."""
    ...

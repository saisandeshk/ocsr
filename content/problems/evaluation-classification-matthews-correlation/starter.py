import math

import numpy as np


def f1(labels: np.ndarray, predictions: np.ndarray) -> float:
    """The F1 of the class 1. Both (N,), 0 or 1."""
    ...


def mcc(labels: np.ndarray, predictions: np.ndarray) -> float:
    """The correlation of truth and answers, from -1 to 1. Both (N,), 0 or 1."""
    ...

import numpy as np


def triangular_lr(
    it: int | np.ndarray, base: float, max_lr: float, step: int, shrink: float = 1.0
) -> float | np.ndarray:
    """The rate at iteration `it`, or for each of an array:
    up and down between base and a peak, `step` iterations each."""
    ...

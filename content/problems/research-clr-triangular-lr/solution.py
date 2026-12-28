import numpy as np


def triangular_lr(
    it: int | np.ndarray, base: float, max_lr: float, step: int, shrink: float = 1.0
) -> float | np.ndarray:
    """The rate at iteration `it`, or for each of an array:
    up and down between base and a peak, `step` iterations each."""
    cycle, place = np.divmod(it, 2 * step)
    height = 1 - np.abs(place / step - 1)
    return base + (max_lr - base) * shrink**cycle * height

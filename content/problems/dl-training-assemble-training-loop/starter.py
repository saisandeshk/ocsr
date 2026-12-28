from typing import Iterable

import numpy as np

from _load import load_solution

linear_forward = load_solution("dl-training-linear-forward").linear_forward
linear_backward = load_solution("dl-training-linear-backward").linear_backward


def mse_loss_and_grad(pred: np.ndarray, target: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean squared error over all elements, and its gradient for pred.

    pred, target: the same shape.
    """
    ...


def train_one_epoch(
    loader: Iterable[tuple[np.ndarray, np.ndarray]],
    weight: np.ndarray,
    bias: np.ndarray,
    lr: float,
) -> tuple[np.ndarray, np.ndarray, float]:
    """One step of gradient descent for each batch.

    loader: gives pairs x (batch, in), y (batch, out). weight: (out, in). bias: (out,).
    Returns the new weight, the new bias, and the mean loss over all examples.
    """
    ...

from typing import Iterable

import numpy as np

from _load import load_solution

linear_forward = load_solution("dl-training-linear-forward").linear_forward
linear_backward = load_solution("dl-training-linear-backward").linear_backward


def mse_loss_and_grad(pred: np.ndarray, target: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean squared error over all elements, and its gradient for pred.

    pred, target: the same shape.
    """
    error = pred - target
    return float((error**2).mean()), 2 * error / error.size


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
    total, examples = 0.0, 0
    for x, y in loader:
        pred = linear_forward(x, weight, bias)
        loss, grad_pred = mse_loss_and_grad(pred, y)
        _, grad_weight, grad_bias = linear_backward(grad_pred, x, weight)
        weight = weight - lr * grad_weight
        bias = bias - lr * grad_bias
        total += loss * len(x)  # a smaller batch counts for less
        examples += len(x)
    return weight, bias, total / examples

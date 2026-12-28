import numpy as np


def softmax_forward(x: np.ndarray) -> np.ndarray:
    """Turns every row along the last axis into probabilities.

    x: (..., n), and the result has the same shape.
    """
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def softmax_backward(grad_output: np.ndarray, output: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the output itself.

    All have the shape (..., n), and every row along the last axis is on its own.
    """
    mean = (grad_output * output).sum(
        axis=-1, keepdims=True
    )  # weighted by the probabilities
    return output * (grad_output - mean)

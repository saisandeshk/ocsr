import numpy as np

from _load import load_solution

linear = load_solution("linear-regression-hypothesis-function").linear
gd_step = load_solution("linear-regression-gd-step").gd_step
sigmoid = load_solution("classification-sigmoid").sigmoid
bce_gradient = load_solution("classification-bce-gradient").bce_gradient


def train_logistic_regression(
    input: np.ndarray, target: np.ndarray, lr: float, epochs: int
) -> tuple[np.ndarray, np.ndarray]:
    """The weights (1, D) and the bias (1,) after this many steps with all examples,
    from a start at 0.

    input: (N, D). target: (N,), 0 or 1.
    """
    weight, bias = np.zeros((1, input.shape[1])), np.zeros(1)
    truth = target[:, None]  # in the shape of the probabilities
    for _ in range(epochs):
        p = sigmoid(linear(input, weight, bias))
        weight, bias = gd_step(weight, bias, *bce_gradient(input, p, truth), lr)
    return weight, bias

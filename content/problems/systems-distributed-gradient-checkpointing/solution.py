import numpy as np


class Layer:
    """h = tanh(x @ W)."""

    def __init__(self, W: np.ndarray):
        self.W = W

    def forward(self, x: np.ndarray) -> np.ndarray:
        return np.tanh(x @ self.W)

    def backward(
        self, x: np.ndarray, grad_out: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """The gradients of the input and of W, from the input x and the gradient
        of the output."""
        delta = grad_out * (1 - np.tanh(x @ self.W) ** 2)
        return delta @ self.W.T, x.T @ delta


def checkpointed_grads(
    layers: list[Layer], x: np.ndarray, grad_out: np.ndarray, every: int
) -> list[np.ndarray]:
    """The gradient of the weights of each layer,
    with only every every-th input kept on the way forward."""
    kept = []
    for i, layer in enumerate(layers):
        if i % every == 0:
            kept.append(x)
        x = layer.forward(x)
    del x

    grads, g = [], grad_out
    while kept:
        inputs = [kept.pop()]
        start = len(kept) * every
        segment = layers[start : start + every]
        for layer in segment[:-1]:
            inputs.append(layer.forward(inputs[-1]))
        for layer in reversed(segment):
            g, grad_W = layer.backward(inputs.pop(), g)
            grads.append(grad_W)
    return grads[::-1]

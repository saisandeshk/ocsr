import numpy as np


class Stage:
    def __init__(self, W: np.ndarray):
        self.W = W
        self.grad = np.zeros_like(W)
        self.kept = {}

    def forward(self, i: int, x: np.ndarray) -> np.ndarray:
        """tanh(x W) for the micro-batch i. x: (n, d_in). Returns (n, d_out)."""
        y = np.tanh(x @ self.W)
        self.kept[i] = x, y
        return y

    def backward(self, i: int, dy: np.ndarray) -> np.ndarray:
        """Adds to grad and returns the gradient for the x of micro-batch i.

        dy: (n, d_out). Returns (n, d_in).
        """
        x, y = self.kept.pop(i)
        e = dy * (1 - y**2)
        self.grad += x.T @ e
        return e @ self.W.T


def train_step(stages: list[Stage], X: np.ndarray, Y: np.ndarray, micro: int) -> float:
    """The loss of a batch that goes through the stages in micro pieces.
    The gradients are left in the stages.

    X: (N, d_in of the first stage). Y: (N, d_out of the last stage).
    """
    outputs = []
    for i, x in enumerate(np.array_split(X, micro)):
        for stage in stages:
            x = stage.forward(i, x)
        outputs.append(x)
    loss = 0.0
    for i, (out, y) in enumerate(zip(outputs, np.array_split(Y, micro))):
        loss += np.sum((out - y) ** 2) / len(X)
        d = 2 / len(X) * (out - y)
        for stage in reversed(stages):
            d = stage.backward(i, d)
    return float(loss)

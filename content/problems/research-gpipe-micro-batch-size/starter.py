import numpy as np


class Stage:
    def __init__(self, W: np.ndarray):
        self.W = W
        self.grad = np.zeros_like(W)
        self.kept = {}

    def forward(self, i: int, x: np.ndarray) -> np.ndarray:
        """tanh(x W) for the micro-batch i. x: (n, d_in). Returns (n, d_out)."""
        ...

    def backward(self, i: int, dy: np.ndarray) -> np.ndarray:
        """Adds to grad and returns the gradient for the x of micro-batch i.

        dy: (n, d_out). Returns (n, d_in).
        """
        ...


def train_step(stages: list[Stage], X: np.ndarray, Y: np.ndarray, micro: int) -> float:
    """The loss of a batch that goes through the stages in micro pieces.
    The gradients are left in the stages.

    X: (N, d_in of the first stage). Y: (N, d_out of the last stage).
    """
    ...

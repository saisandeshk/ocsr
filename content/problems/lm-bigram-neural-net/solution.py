import numpy as np


def log_softmax(scores: np.ndarray) -> np.ndarray:
    shifted = scores - scores.max(axis=-1, keepdims=True)
    return shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))


def bigram_net_loss(W: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> float:
    """The mean of -log p(ys | xs), where row x of W holds the scores
    for what comes after x."""
    return float(-log_softmax(W[xs])[np.arange(len(xs)), ys].mean())


def bigram_net_gradient(W: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """The gradient of the loss for W. (V, V)."""
    share = np.exp(log_softmax(W[xs]))
    share[np.arange(len(xs)), ys] -= 1
    grad = np.zeros(W.shape)
    np.add.at(
        grad, xs, share / len(xs)
    )  # a row that was used often gets all of its shares
    return grad


def train_bigram_net(
    xs: np.ndarray, ys: np.ndarray, V: int, steps: int, lr: float
) -> np.ndarray:
    """W after so many steps of gradient descent from zeros."""
    W = np.zeros((V, V))
    for _ in range(steps):
        W -= lr * bigram_net_gradient(W, xs, ys)
    return W

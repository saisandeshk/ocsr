import numpy as np


def follow(frozen: list[np.ndarray], net: list[np.ndarray], tau: float) -> None:
    """Moves each array of frozen by the part tau of the way towards
    that of net, in place."""
    for old, new in zip(frozen, net):
        old += tau * (new - old)


def learn(
    x: np.ndarray,
    x_next: np.ndarray,
    r: np.ndarray,
    gamma: float,
    lr: float,
    steps: int,
    every: int,
    tau: float,
) -> np.ndarray:
    """The values of all states after each step, (steps, S).

    x, x_next: (S, K), r: (S,).
    """
    w, frozen = np.zeros(x.shape[1]), np.zeros(x.shape[1])
    values = np.zeros((steps, len(x)))
    for n in range(steps):
        if n % every == 0:
            follow([frozen], [w], tau)
        error = r + gamma * x_next @ frozen - x @ w
        w += lr / len(x) * x.T @ error
        values[n] = x @ w
    return values

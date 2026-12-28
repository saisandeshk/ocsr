import numpy as np


def follow(frozen: list[np.ndarray], net: list[np.ndarray], tau: float) -> None:
    """Moves each array of frozen by the part tau of the way towards
    that of net, in place."""
    ...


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
    ...

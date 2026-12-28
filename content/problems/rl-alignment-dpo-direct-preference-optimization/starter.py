import numpy as np


def log_policy(w: np.ndarray, features: np.ndarray) -> np.ndarray:
    """The log-probability of each answer, (K,).

    w: (D,). features: (K, D), a row for each answer.
    """
    ...


def dpo_gradient(
    w: np.ndarray,
    w_ref: np.ndarray,
    features: np.ndarray,
    pairs: list[tuple[int, int]],
    beta: float,
) -> np.ndarray:
    """The gradient of the DPO loss with respect to w, (D,).

    A pair holds the rows of the chosen and the rejected.
    """
    ...


def train(
    w_ref: np.ndarray,
    features: np.ndarray,
    pairs: list[tuple[int, int]],
    beta: float,
    lr: float,
    steps: int,
) -> np.ndarray:
    """The weights after so many steps against the gradient,
    starting at the reference."""
    ...

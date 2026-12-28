import numpy as np


def log_policy(w: np.ndarray, features: np.ndarray) -> np.ndarray:
    """The log-probability of each answer, (K,).

    w: (D,). features: (K, D), a row for each answer.
    """
    scores = features @ w
    scores = scores - scores.max()
    return scores - np.log(np.exp(scores).sum())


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
    chosen, rejected = np.transpose(pairs)
    change = log_policy(w, features) - log_policy(w_ref, features)
    margin = beta * (change[chosen] - change[rejected])
    pull = beta * np.exp(-np.logaddexp(0, margin))
    return -np.mean(pull[:, None] * (features[chosen] - features[rejected]), axis=0)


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
    w = w_ref.copy()
    for _ in range(steps):
        w = w - lr * dpo_gradient(w, w_ref, features, pairs, beta)
    return w

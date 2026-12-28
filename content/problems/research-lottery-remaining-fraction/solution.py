from collections.abc import Callable

import numpy as np


def prune(w: np.ndarray, mask: np.ndarray, share: float) -> np.ndarray:
    """A new mask, (P,), in which this share of the weights that are left is gone:
    the smallest of w, (P,)."""
    left = np.flatnonzero(mask)
    by_size = left[np.argsort(np.abs(w[left]), kind="stable")]
    mask = mask.copy()
    mask[by_size[: round(share * len(left))]] = 0
    return mask


def find_ticket(
    start: np.ndarray,
    train: Callable[[np.ndarray, np.ndarray], np.ndarray],
    rounds: int,
    share: float,
) -> np.ndarray:
    """The mask, (P,), of the weights that are left after some rounds of training
    from the start and pruning."""
    mask = np.ones(len(start))
    for _ in range(rounds):
        mask = prune(train(start, mask), mask, share)
    return mask


# Ready to use:
INPUTS, UNITS = 8, 24
_rng = np.random.default_rng(0)
_X = _rng.normal(size=(200, INPUTS))
_y = np.abs(_X[:, 0] + _X[:, 1]) - np.abs(_X[:, 2] - _X[:, 3])


def _loss_and_slope(w: np.ndarray) -> tuple[float, np.ndarray]:
    A, b = w[: INPUTS * UNITS].reshape(INPUTS, UNITS), w[INPUTS * UNITS :]
    hidden = np.maximum(_X @ A, 0)
    rest = hidden @ b - _y
    back = _X.T @ ((rest[:, None] * b) * (hidden > 0))
    return rest @ rest / len(_y), np.concatenate(
        [back.ravel(), hidden.T @ rest]
    ) * 2 / len(_y)


def new_start(seed: int) -> np.ndarray:
    """Random weights for the network, (216,)."""
    rng = np.random.default_rng(seed)
    first, second = rng.normal(size=INPUTS * UNITS), rng.normal(size=UNITS)
    return np.concatenate([first / np.sqrt(INPUTS), second / np.sqrt(UNITS)])


def loss(w: np.ndarray) -> float:
    """The mean squared error of the network with these weights."""
    return float(_loss_and_slope(w)[0])


def train(w: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """400 steps of Adam from the weights w, in which the weights without a 1
    in the mask stay 0."""
    w = w * mask
    m, v = np.zeros_like(w), np.zeros_like(w)
    for t in range(1, 401):
        slope = _loss_and_slope(w)[1] * mask
        m, v = 0.9 * m + 0.1 * slope, 0.999 * v + 0.001 * slope**2
        w = w - 0.02 * (m / (1 - 0.9**t)) / (np.sqrt(v / (1 - 0.999**t)) + 1e-8)
    return w

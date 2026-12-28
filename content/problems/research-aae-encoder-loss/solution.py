from collections.abc import Callable

import numpy as np


def judge_gradient(w: np.ndarray, dice: np.ndarray, codes: np.ndarray) -> np.ndarray:
    """The slope of the judge's loss in its weights w, (3,), for dice rolls, (N,),
    and codes, (M,). Returns (3,)."""
    real, fake = features(dice), features(codes)
    return -(1 - _sigmoid(real @ w)) @ real / len(dice) + _sigmoid(
        fake @ w
    ) @ fake / len(codes)


def fooling_gradient(w: np.ndarray, codes: np.ndarray) -> np.ndarray:
    """The slope of the encoder's loss in each of its codes, (M,),
    if the judge has the weights w. Returns (M,)."""
    return -(1 - _sigmoid(features(codes) @ w)) * (w[1] + 2 * w[2] * codes) / len(codes)


def _sigmoid(s):
    return 1 / (1 + np.exp(-s))


# Ready to use:


def features(z: np.ndarray) -> np.ndarray:
    """What the judge looks at: 1, z and z squared. (N,) to (N, 3)."""
    return np.stack([np.ones_like(z), z, z**2], axis=1)


def train(rounds: int) -> tuple[Callable, Callable]:
    """Encoder z = a x + b and decoder x = c z + d after so many
    rounds, as functions."""
    rng = np.random.default_rng(0)
    a, b, c, d, w = 0.1, 0.0, 1.0, 0.0, np.zeros(3)
    for _ in range(rounds):
        x = rng.normal(10, 2, size=256)
        z = a * x + b
        error = c * z + d - x
        c, d = c - 0.04 * np.mean(error * z), d - 0.04 * np.mean(error)
        for _ in range(5):
            w = w - 0.1 * judge_gradient(w, rng.normal(size=256), z)
        push = fooling_gradient(w, z)
        a, b = a - 0.02 * push @ (x - 10), b - 0.02 * push.sum()
    return lambda x: a * x + b, lambda z: c * z + d

from collections.abc import Callable

import numpy as np

Score = Callable[[np.ndarray], np.ndarray]


def improve(
    score: Score,
    mean: np.ndarray,
    std: np.ndarray,
    n: int,
    keep: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """The mean and the spread, (D,), of the best of n sets of weights that were drawn
    around the old mean."""
    W = mean + std * rng.normal(size=(n, len(mean)))
    best = W[np.argsort(-score(W), kind="stable")[:keep]]
    return best.mean(axis=0), best.std(axis=0) + 0.02


def search(
    score: Score, D: int, rounds: int, n: int, keep: int, rng: np.random.Generator
) -> np.ndarray:
    """Weights, (D,), with a high score, found in so many rounds."""
    mean, std = np.zeros(D), np.ones(D)
    for _ in range(rounds):
        mean, std = improve(score, mean, std, n, keep, rng)
    return mean


# Ready to use:
def balance(W: np.ndarray, seed: int) -> np.ndarray:
    """For how many steps, at most 500, each row of W, (n, 4), keeps the pole up.

    All begin in the same way.
    """
    state = np.tile(np.random.default_rng(seed).uniform(-0.05, 0.05, 4), (len(W), 1))
    steps, up = np.zeros(len(W), int), np.ones(len(W), bool)
    for _ in range(500):
        x, dx, a, da = state.T
        push = np.where(np.sum(W * state, axis=1) > 0, 10.0, -10.0)
        m = (push + 0.05 * da**2 * np.sin(a)) / 1.1
        dda = (9.8 * np.sin(a) - np.cos(a) * m) / (0.5 * (4 / 3 - np.cos(a) ** 2 / 11))
        ddx = m - 0.05 * dda * np.cos(a) / 1.1
        state = state + 0.02 * np.stack([dx, ddx, da, dda], axis=1)
        up &= (np.abs(state[:, 0]) < 2.4) & (np.abs(state[:, 2]) < 0.2095)
        steps += up
        if not up.any():
            break
    return steps

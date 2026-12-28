from itertools import product

import numpy as np

from _load import load_solution

learn_weights = load_solution("rl-linear-approx").learn_weights


def frequencies(order: int, dims: int) -> np.ndarray:
    """All combinations of dims whole numbers from 0 to order, (K, dims),
    the last column changing fastest."""
    return np.array(list(product(range(order + 1), repeat=dims)))


def wave_features(
    states: np.ndarray, low: np.ndarray, high: np.ndarray, order: int
) -> np.ndarray:
    """The cosine waves of all states, (N, K). states: (N, D), low and high: (D,)."""
    x = (states - low) / (high - low)
    return np.cos(np.pi * x @ frequencies(order, states.shape[1]).T)


# Ready to use:


def strolls(
    games: int, rng: np.random.Generator
) -> list[tuple[int, float, int | None]]:
    """The steps (s, r, t) of walks over the places 0 to 49, with jumps of 1 to 5.

    Each step costs 0.01.
    """
    steps = []
    for _ in range(games):
        s = int(rng.integers(50))
        while s is not None:
            t = s + int(rng.integers(1, 6)) * (1 if rng.random() < 0.5 else -1)
            t = t if 0 <= t < 50 else None
            steps.append((s, -0.01, t))
            s = t
    return steps


def cost() -> np.ndarray:
    """What each of the 50 places is worth, (50,), from the map of the walk."""
    far = np.abs(np.arange(50)[:, None] - np.arange(50))
    P = ((far > 0) & (far <= 5)) / 10
    return np.linalg.solve(np.eye(50) - P, np.full(50, -0.01))

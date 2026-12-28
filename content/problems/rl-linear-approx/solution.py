import numpy as np


def linear_td_update(
    w: np.ndarray,
    phi: np.ndarray,
    reward: float,
    next_phi: np.ndarray,
    gamma: float,
    alpha: float,
) -> np.ndarray:
    """The weights after one step, (K,).

    w, phi and next_phi: (K,), with zeros for next_phi at the end of a game.
    """
    surprise = reward + gamma * (w @ next_phi) - w @ phi
    return w + alpha * surprise * phi


def learn_weights(
    steps: list[tuple[int, float, int | None]],
    features: np.ndarray,
    gamma: float,
    alpha: float,
) -> np.ndarray:
    """The weights (K,) after all steps (s, r, t), beginning with zeros.

    features: (S, K).
    """
    w = np.zeros(features.shape[1])
    nothing = np.zeros_like(w)
    for s, r, t in steps:
        w = linear_td_update(
            w, features[s], r, nothing if t is None else features[t], gamma, alpha
        )
    return w


# Ready to use:


def walks(games: int, rng: np.random.Generator) -> list[tuple[int, float, int | None]]:
    """The steps of so many walks over the places 0 to 999, from the middle,
    with jumps of 1 to 100."""
    steps = []
    for _ in range(games):
        s = 500
        while s is not None:
            t = s + int(rng.integers(1, 101)) * (1 if rng.random() < 0.5 else -1)
            r = -1.0 if t < 0 else 1.0 if t > 999 else 0.0
            t = None if r else t
            steps.append((s, r, t))
            s = t
    return steps


def truth() -> np.ndarray:
    """What each of the 1,000 places is worth, (1000,), from the map of the walk."""
    s = np.arange(1000)
    far = np.abs(s[:, None] - s)
    P = ((far > 0) & (far <= 100)) / 200
    ends = np.clip(s - 899, 0, None) - np.clip(100 - s, 0, None)
    return np.linalg.solve(np.eye(1000) - P, ends / 200)

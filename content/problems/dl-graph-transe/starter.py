import numpy as np


def distance(E: np.ndarray, R: np.ndarray, triples: np.ndarray) -> np.ndarray:
    """How far each fact is from being true, (n,).

    E is (N, D), R (M, D), triples (n, 3).
    """
    ...


def margin_loss(good: np.ndarray, bad: np.ndarray, margin: float) -> float:
    """The mean of what is missing until each false fact is further off than the true
    one by the margin."""
    ...


def tail_rank(
    E: np.ndarray,
    R: np.ndarray,
    triple: tuple[int, int, int],
    known: set[tuple[int, int, int]],
) -> float:
    """The place of t among all answers to (h, r, ?),
    without the other answers that are known to be right."""
    ...


# Ready to use:


def train(
    triples: list, N: int, M: int, D: int = 2, steps: int = 1500
) -> tuple[np.ndarray, np.ndarray]:
    """Points for N things, (N, D), and steps for M relations, (M, D),
    learned from true facts."""
    rng, good = np.random.default_rng(0), np.array(triples)
    E, R = rng.normal(size=(N, D)), rng.normal(size=(M, D))
    for _ in range(steps):
        bad = good.copy()
        bad[np.arange(len(bad)), rng.choice([0, 2], size=len(bad))] = rng.integers(
            0, N, size=len(bad)
        )
        near, far = distance(E, R, good), distance(E, R, bad)
        active = 1 + near - far > 0
        dE, dR = np.zeros_like(E), np.zeros_like(R)
        for facts, away, sign in ((good, near, 1), (bad, far, -1)):
            h, r, t = facts.T
            pull = (sign * active / np.maximum(away, 1e-9))[:, None] * (
                E[h] + R[r] - E[t]
            )
            np.add.at(dE, h, pull)
            np.add.at(dR, r, pull)
            np.add.at(dE, t, -pull)
        E, R = E - 0.05 * dE, R - 0.05 * dR
    return E, R

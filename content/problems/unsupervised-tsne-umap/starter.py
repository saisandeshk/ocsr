import numpy as np


def affinities(X: np.ndarray, perplexity: float) -> np.ndarray:
    """The probability of each point j as a neighbor of i, (N, N),
    with this perplexity in every row. X: (N, D)."""
    ...


def gradient(P: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """The slope of the loss for each place on the paper, (N, 2).

    P: (N, N). Y: (N, 2).
    """
    ...


# Ready to use:


def draw(X: np.ndarray, perplexity: float, seed: int = 0) -> np.ndarray:
    """A map of the rows of X, (N, 2)."""
    P = affinities(X, perplexity)
    P = (P + P.T) / (2 * len(X))
    Y = 0.01 * np.random.default_rng(seed).normal(size=(len(X), 2))
    speed = np.zeros_like(Y)
    for step in range(400):
        early = step < 100
        speed = (0.5 if early else 0.8) * speed - 20 * gradient(
            4 * P if early else P, Y
        )
        Y = Y + speed
    return Y


def widths_and_gaps(
    X: np.ndarray, group: np.ndarray
) -> tuple[list[float], list[float]]:
    """How wide the groups 0, 1 and 2 are, and the distances of their centers: 0 to 1,
    1 to 2, 0 to 2."""
    centers = np.array([X[group == k].mean(axis=0) for k in range(3)])
    widths = [
        float(np.sqrt(((X[group == k] - centers[k]) ** 2).sum(axis=1).mean()).round())
        for k in range(3)
    ]
    return widths, [
        float(np.linalg.norm(centers[a] - centers[b]).round())
        for a, b in ((0, 1), (1, 2), (0, 2))
    ]

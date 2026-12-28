import numpy as np


def responsibilities(S: np.ndarray, A: np.ndarray) -> np.ndarray:
    """How much better each k is for each i than the best alternative, (N, N)."""
    total = A + S
    rows, first = np.arange(len(S)), total.argmax(axis=1)
    largest = total[rows, first]
    total[rows, first] = -np.inf
    rivals = np.repeat(largest[:, None], len(S), axis=1)
    rivals[rows, first] = total.max(axis=1)
    return S - rivals


def availabilities(R: np.ndarray) -> np.ndarray:
    """How much support each k has from others than i, (N, N)."""
    P = np.maximum(R, 0)
    np.fill_diagonal(P, np.diag(R))
    support = P.sum(axis=0) - P
    A = np.minimum(support, 0)
    np.fill_diagonal(A, np.diag(support))
    return A


def affinity_propagation(
    S: np.ndarray, damping: float = 0.5, rounds: int = 200
) -> np.ndarray:
    """The number of the representative of each point, (N,).

    S: (N, N), with the preferences on the diagonal.
    """
    R = A = np.zeros(S.shape)
    for _ in range(rounds):
        R = damping * R + (1 - damping) * responsibilities(S, A)
        A = damping * A + (1 - damping) * availabilities(R)
    elected = np.flatnonzero(np.diag(A + R) > 0)
    if not len(elected):
        return np.full(len(S), -1)
    choice = elected[S[:, elected].argmax(axis=1)]
    choice[elected] = elected
    return choice

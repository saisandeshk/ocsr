import numpy as np


def spread(
    W: np.ndarray, dim: int, rounds: int, rng: np.random.Generator
) -> np.ndarray:
    """An arrow of length 1 for each point, turned away from those of its neighbors.

    W: (n, n), symmetric. Returns (n, dim).
    """
    V = rng.normal(size=(len(W), dim))
    V /= np.linalg.norm(V, axis=1, keepdims=True)
    for _ in range(rounds):
        for i in range(len(W)):
            pull = W[i] @ V
            if length := np.linalg.norm(pull):
                V[i] = -pull / length
    return V


def cut_by_planes(
    W: np.ndarray, V: np.ndarray, tries: int, rng: np.random.Generator
) -> tuple[float, np.ndarray]:
    """The best cut that random planes make: its weight, and who is on the one side.

    W: (n, n), V: (n, dim). The side is (n,), bool.
    """
    planes = rng.normal(size=(tries, V.shape[1]))
    sides = planes @ V.T >= 0
    values = [W[side][:, ~side].sum() for side in sides]
    best = np.argmax(values)
    return float(values[best]), sides[best]


def upper_bound(W: np.ndarray, V: np.ndarray) -> float:
    """A weight that no cut exceeds, whatever the arrows V are."""
    lengths = np.linalg.norm(W @ V, axis=1)
    smallest = np.linalg.eigvalsh(W + np.diag(lengths))[0]
    return float((W.sum() + lengths.sum() - len(W) * smallest) / 4)

import numpy as np


def lvq1_step(
    prototypes: np.ndarray,
    proto_labels: np.ndarray,
    x: np.ndarray,
    label: int,
    lr: float,
) -> tuple[np.ndarray, int]:
    """(new prototypes, number of the one that moved) after one row x, (D,).

    prototypes: (P, D).
    """
    winner = int(((prototypes - x) ** 2).sum(axis=1).argmin())
    sign = 1 if proto_labels[winner] == label else -1
    moved = prototypes.astype(float)
    moved[winner] += sign * lr * (x - moved[winner])
    return moved, winner


def lvq1_train(
    prototypes: np.ndarray,
    proto_labels: np.ndarray,
    X: np.ndarray,
    y: np.ndarray,
    lr: float,
    rounds: int,
) -> np.ndarray:
    """The prototypes, (P, D), after so many rounds through all rows,
    with steps that get smaller."""
    prototypes = prototypes.astype(float)
    for r in range(rounds):
        for x, label in zip(X, y):
            prototypes, _ = lvq1_step(
                prototypes, proto_labels, x, label, lr * (1 - r / rounds)
            )
    return prototypes


def classify(
    prototypes: np.ndarray, proto_labels: np.ndarray, X: np.ndarray
) -> np.ndarray:
    """The label of the nearest prototype for each row, (N,). X: (N, D)."""
    distances = ((X[:, None] - prototypes) ** 2).sum(axis=2)
    return proto_labels[distances.argmin(axis=1)]

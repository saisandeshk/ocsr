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
    ...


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
    ...


def classify(
    prototypes: np.ndarray, proto_labels: np.ndarray, X: np.ndarray
) -> np.ndarray:
    """The label of the nearest prototype for each row, (N,). X: (N, D)."""
    ...

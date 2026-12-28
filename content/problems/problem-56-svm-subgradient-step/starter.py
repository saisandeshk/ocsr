import numpy as np

from _load import load_solution

svm_objective = load_solution("problem-55-linear-svm-hinge-loss").svm_objective


def svm_subgradient(
    X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float, reg: float
) -> tuple[np.ndarray, float]:
    """The slopes of the objective for w, (d,), and b.

    An example with a margin of exactly 1 does not count.
    """
    ...


def train_svm(
    X: np.ndarray, y: np.ndarray, reg: float, lr: float, steps: int
) -> tuple[np.ndarray, float]:
    """The best (w, b) on the way of so many steps from 0.

    X: (N, d). y: (N,), -1 or 1.
    """
    ...

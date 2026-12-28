import numpy as np


def distillation_loss(
    student: np.ndarray, teacher: np.ndarray, labels: np.ndarray, T: float, alpha: float
) -> float:
    """The mean loss of a student that listens to a teacher and to the labels.

    student, teacher: scores (N, C). labels: the correct classes (N,). T: temperature.
    alpha: weight of the teacher.
    """
    ...


def distillation_gradient(
    student: np.ndarray, teacher: np.ndarray, labels: np.ndarray, T: float, alpha: float
) -> np.ndarray:
    """The derivative of the loss with respect to the scores of the student, (N, C)."""
    ...


# Ready to use:


def log_softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=-1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=-1, keepdims=True))

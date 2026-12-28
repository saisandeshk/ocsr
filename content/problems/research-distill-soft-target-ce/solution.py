import numpy as np


def distillation_loss(
    student: np.ndarray, teacher: np.ndarray, labels: np.ndarray, T: float, alpha: float
) -> float:
    """The mean loss of a student that listens to a teacher and to the labels.

    student, teacher: scores (N, C). labels: the correct classes (N,). T: temperature.
    alpha: weight of the teacher.
    """
    p, q = log_softmax(teacher / T), log_softmax(student / T)
    apart = np.sum(np.exp(p) * (p - q), axis=-1)
    wrong = -log_softmax(student)[np.arange(len(labels)), labels]
    return float(np.mean(alpha * T**2 * apart + (1 - alpha) * wrong))


def distillation_gradient(
    student: np.ndarray, teacher: np.ndarray, labels: np.ndarray, T: float, alpha: float
) -> np.ndarray:
    """The derivative of the loss with respect to the scores of the student, (N, C)."""
    soft = np.exp(log_softmax(student / T)) - np.exp(log_softmax(teacher / T))
    hard = np.exp(log_softmax(student))
    hard[np.arange(len(labels)), labels] -= 1
    return (alpha * T * soft + (1 - alpha) * hard) / len(labels)


def log_softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=-1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=-1, keepdims=True))

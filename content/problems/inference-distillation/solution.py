import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def _log_softmax(x: np.ndarray) -> np.ndarray:
    """The logarithm of the softmax of every row, finite also where the softmax is 0."""
    x = x - x.max(axis=1, keepdims=True)
    return x - np.log(np.exp(x).sum(axis=1, keepdims=True))


def distillation_loss(
    student: np.ndarray,
    teacher: np.ndarray,
    labels: np.ndarray,
    T: float = 2.0,
    alpha: float = 0.5,
) -> float:
    """alpha times T^2 KL to the teacher plus (1 - alpha) times the cross-entropy.

    Logits (N, C), labels (N,).
    """
    log_p, log_q = _log_softmax(teacher / T), _log_softmax(student / T)
    soft = np.sum(np.exp(log_p) * (log_p - log_q), axis=1).mean()
    hard = -_log_softmax(student)[np.arange(len(labels)), labels].mean()
    return float(alpha * T**2 * soft + (1 - alpha) * hard)


def distillation_gradient(
    student: np.ndarray,
    teacher: np.ndarray,
    labels: np.ndarray,
    T: float = 2.0,
    alpha: float = 0.5,
) -> np.ndarray:
    """The gradient of distillation_loss with respect to the logits
    of the student, (N, C)."""
    soft = softmax_last_axis(student / T) - softmax_last_axis(teacher / T)
    hard = softmax_last_axis(student)
    hard[np.arange(len(labels)), labels] -= 1
    return (alpha * T * soft + (1 - alpha) * hard) / len(labels)

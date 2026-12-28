import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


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
    ...


def distillation_gradient(
    student: np.ndarray,
    teacher: np.ndarray,
    labels: np.ndarray,
    T: float = 2.0,
    alpha: float = 0.5,
) -> np.ndarray:
    """The gradient of distillation_loss with respect to the logits
    of the student, (N, C)."""
    ...

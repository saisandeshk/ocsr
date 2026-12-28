import numpy as np


def _kl(p: np.ndarray, q: np.ndarray) -> float:
    """KL(p || q), the mean over the rows."""
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = np.where(p > 0, p * np.log(p / q), 0)
    return float(terms.sum(axis=-1).mean())


def distillation_loss(teacher_probs: np.ndarray, student_probs: np.ndarray) -> float:
    """How far the student is from the teacher, who weights the words. Both (N, V)."""
    return _kl(teacher_probs, student_probs)


def rlhf_kl_penalty(
    policy_probs: np.ndarray, reference_probs: np.ndarray, beta: float
) -> float:
    """beta times how far the policy has gone from its reference.

    The policy weights the words. Both (N, V).
    """
    return beta * _kl(policy_probs, reference_probs)

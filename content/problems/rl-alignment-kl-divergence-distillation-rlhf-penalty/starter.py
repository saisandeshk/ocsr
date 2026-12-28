import numpy as np


def distillation_loss(teacher_probs: np.ndarray, student_probs: np.ndarray) -> float:
    """How far the student is from the teacher, who weights the words. Both (N, V)."""
    ...


def rlhf_kl_penalty(
    policy_probs: np.ndarray, reference_probs: np.ndarray, beta: float
) -> float:
    """beta times how far the policy has gone from its reference.

    The policy weights the words. Both (N, V).
    """
    ...

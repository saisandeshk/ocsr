import numpy as np

from _load import load_solution

_reward_model = load_solution("lm-reward-model-loss")
reward_model_loss, reward_gradients = (
    _reward_model.reward_model_loss,
    _reward_model.reward_gradients,
)


def dpo_implicit_reward(
    pi_logp: np.ndarray, ref_logp: np.ndarray, beta: float
) -> np.ndarray:
    """beta times how much more likely an answer has become, as logarithms. All (N,)."""
    return beta * (pi_logp - ref_logp)


def dpo_loss(
    pi_chosen: np.ndarray,
    pi_rejected: np.ndarray,
    ref_chosen: np.ndarray,
    ref_rejected: np.ndarray,
    beta: float,
) -> float:
    """The loss of a reward model for the implicit rewards.

    All log-probabilities of whole answers, (N,).
    """
    return reward_model_loss(
        dpo_implicit_reward(pi_chosen, ref_chosen, beta),
        dpo_implicit_reward(pi_rejected, ref_rejected, beta),
    )


def dpo_gradients(
    pi_chosen: np.ndarray,
    pi_rejected: np.ndarray,
    ref_chosen: np.ndarray,
    ref_rejected: np.ndarray,
    beta: float,
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients of dpo_loss with respect to pi_chosen
    and pi_rejected, (N,) each."""
    grad_chosen, grad_rejected = reward_gradients(
        dpo_implicit_reward(pi_chosen, ref_chosen, beta),
        dpo_implicit_reward(pi_rejected, ref_rejected, beta),
    )
    return beta * grad_chosen, beta * grad_rejected

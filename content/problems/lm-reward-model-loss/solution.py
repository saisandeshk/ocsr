import numpy as np


def reward_model_loss(r_chosen: np.ndarray, r_rejected: np.ndarray) -> float:
    """The mean of -log sigmoid(r_chosen - r_rejected) over the pairs. Both (N,)."""
    return float(np.logaddexp(0, r_rejected - r_chosen).mean())


def reward_gradients(
    r_chosen: np.ndarray, r_rejected: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients of the loss with respect to both arrays of scores."""
    surprise = np.exp(-np.logaddexp(0, r_chosen - r_rejected)) / len(
        r_chosen
    )  # P(rejected wins) / N
    return -surprise, surprise


def preference_accuracy(r_chosen: np.ndarray, r_rejected: np.ndarray) -> float:
    """The part of the pairs in which the chosen answer has the higher score."""
    return float((r_chosen > r_rejected).mean())

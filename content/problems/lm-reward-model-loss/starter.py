import numpy as np


def reward_model_loss(r_chosen: np.ndarray, r_rejected: np.ndarray) -> float:
    """The mean of -log sigmoid(r_chosen - r_rejected) over the pairs. Both (N,)."""
    ...


def reward_gradients(
    r_chosen: np.ndarray, r_rejected: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients of the loss with respect to both arrays of scores."""
    ...


def preference_accuracy(r_chosen: np.ndarray, r_rejected: np.ndarray) -> float:
    """The part of the pairs in which the chosen answer has the higher score."""
    ...

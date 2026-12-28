import numpy as np


def tilt(ref: np.ndarray, rewards: np.ndarray, beta: float) -> np.ndarray:
    """The best model if the distance from ref costs beta, (K,).

    ref: probabilities, (K,). rewards: (K,).
    """
    ...


def implied_rewards(policy: np.ndarray, ref: np.ndarray, beta: float) -> np.ndarray:
    """The rewards for which this model is the best one, (K,),
    with a mean of 0 under ref."""
    ...


def best_within(ref: np.ndarray, rewards: np.ndarray, limit: float) -> np.ndarray:
    """The model with the highest expected reward whose KL divergence from ref
    is at most `limit`, (K,)."""
    ...

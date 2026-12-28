import numpy as np


def tilt(ref: np.ndarray, rewards: np.ndarray, beta: float) -> np.ndarray:
    """The best model if the distance from ref costs beta, (K,).

    ref: probabilities, (K,). rewards: (K,).
    """
    scores = np.log(ref) + rewards / beta
    odds = np.exp(scores - scores.max())
    return odds / odds.sum()


def implied_rewards(policy: np.ndarray, ref: np.ndarray, beta: float) -> np.ndarray:
    """The rewards for which this model is the best one, (K,),
    with a mean of 0 under ref."""
    rewards = beta * np.log(policy / ref)
    return rewards - ref @ rewards


def best_within(ref: np.ndarray, rewards: np.ndarray, limit: float) -> np.ndarray:
    """The model with the highest expected reward whose KL divergence from ref
    is at most `limit`, (K,)."""
    low, high = 1e-3, 1e6
    for _ in range(100):
        beta = np.sqrt(low * high)
        low, high = (
            (beta, high)
            if distance(tilt(ref, rewards, beta), ref) > limit
            else (low, beta)
        )
    return tilt(ref, rewards, high)


def distance(policy: np.ndarray, ref: np.ndarray) -> float:
    said = policy > 0
    return float(np.sum(policy[said] * np.log(policy[said] / ref[said])))

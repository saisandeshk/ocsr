import numpy as np


def _is_real(lengths: np.ndarray, T: int) -> np.ndarray:
    return np.arange(T) < lengths[:, None]


def kl_penalized_rewards(
    logp_policy: np.ndarray,
    logp_ref: np.ndarray,
    final_reward: np.ndarray,
    lengths: np.ndarray,
    beta: float,
) -> np.ndarray:
    """A penalty for each word, and the points at the last real one.

    logp: (B, T). final_reward, lengths: (B,).
    """
    B, T = logp_policy.shape
    rewards = np.where(_is_real(lengths, T), -beta * (logp_policy - logp_ref), 0)
    rewards[np.arange(B), lengths - 1] += final_reward
    return rewards


def mean_kl(
    logp_policy: np.ndarray, logp_ref: np.ndarray, lengths: np.ndarray
) -> float:
    """The mean of logp_policy - logp_ref over all real words.

    logp: (B, T). lengths: (B,).
    """
    return float(
        (logp_policy - logp_ref)[_is_real(lengths, logp_policy.shape[1])].mean()
    )

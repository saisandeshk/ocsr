import numpy as np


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
    ...


def mean_kl(
    logp_policy: np.ndarray, logp_ref: np.ndarray, lengths: np.ndarray
) -> float:
    """The mean of logp_policy - logp_ref over all real words.

    logp: (B, T). lengths: (B,).
    """
    ...

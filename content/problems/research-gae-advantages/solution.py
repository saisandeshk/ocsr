import numpy as np


def batch_gae(
    rewards: np.ndarray,
    values: np.ndarray,
    lengths: np.ndarray,
    ended: np.ndarray,
    last_values: np.ndarray,
    gamma: float,
    lam: float,
) -> np.ndarray:
    """The advantage of every word, (B, T), and 0 for filler.

    rewards, values: (B, T). lengths, ended, last_values: (B,).
    last_values count for answers that were cut off.
    """
    (B, T), rows = values.shape, np.arange(len(values))
    after = np.zeros((B, T))
    after[:, :-1] = values[:, 1:]
    after[rows, lengths - 1] = np.where(ended, 0.0, last_values)
    real = np.arange(T) < lengths[:, None]
    surprises = np.where(real, rewards + gamma * after - values, 0.0)

    advantages, later = np.zeros((B, T)), np.zeros(B)
    for t in reversed(range(T)):
        later = surprises[:, t] + gamma * lam * later
        advantages[:, t] = later
    return advantages


def normalized(advantages: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """The advantages with mean 0 and standard deviation 1 over all real words, (B, T),
    and 0 for filler."""
    real = np.arange(advantages.shape[1]) < lengths[:, None]
    mean, spread = advantages[real].mean(), advantages[real].std()
    if spread == 0:
        return np.zeros(advantages.shape)
    return np.where(real, (advantages - mean) / spread, 0.0)

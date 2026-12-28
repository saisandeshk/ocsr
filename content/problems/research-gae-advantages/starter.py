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
    ...


def normalized(advantages: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """The advantages with mean 0 and standard deviation 1 over all real words, (B, T),
    and 0 for filler."""
    ...

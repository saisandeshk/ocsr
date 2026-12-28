import numpy as np


def n_step_targets(
    rewards: np.ndarray, values: np.ndarray, done: np.ndarray, gamma: float, n: int
) -> np.ndarray:
    """The goal of each step, (T,): up to n rewards, (T,),
    and then what the critic says, values, (T + 1,)."""
    ...

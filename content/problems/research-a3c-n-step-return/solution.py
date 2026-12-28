import numpy as np


def n_step_targets(
    rewards: np.ndarray, values: np.ndarray, done: np.ndarray, gamma: float, n: int
) -> np.ndarray:
    """The goal of each step, (T,): up to n rewards, (T,),
    and then what the critic says, values, (T + 1,)."""
    goals = values.astype(float)
    for _ in range(min(n, len(rewards))):
        # The position after the recording keeps the value of the critic.
        goals = np.append(rewards + gamma * np.where(done, 0.0, goals[1:]), values[-1])
    return goals[:-1]

from collections.abc import Callable

import numpy as np


def team_reward(choices: np.ndarray, evenings: int, c: float) -> float:
    """What the week is worth for all together, if the people, (N,),
    have chosen these evenings."""
    ...


def difference_rewards(choices: np.ndarray, evenings: int, c: float) -> np.ndarray:
    """How much less the week would be worth without each of the people, (N,)."""
    ...


# Ready to use:
def learn(
    reward: Callable[[np.ndarray], np.ndarray], rounds: int, seed: int
) -> np.ndarray:
    """The choices of 60 agents after so many weeks.

    Each one remembers what each evening has brought.
    """
    rng = np.random.default_rng(seed)
    value = np.zeros((60, 6))
    everybody = np.arange(60)
    for week in range(rounds):
        best = (value + 1e-9 * rng.random((60, 6))).argmax(axis=1)
        curious = rng.random(60) < max(0.02, 0.3 * 0.985**week)
        choices = np.where(curious, rng.integers(0, 6, 60), best)
        value[everybody, choices] += 0.1 * (reward(choices) - value[everybody, choices])
    return value.argmax(axis=1)

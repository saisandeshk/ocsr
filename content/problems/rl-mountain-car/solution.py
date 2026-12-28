from collections.abc import Callable

import numpy as np


def steps_to_goal(policy: Callable[[float, float], int], most: int) -> int | None:
    """After how many steps the car is at the goal with this policy,
    or None if it takes more than `most`."""
    x, v = -0.5, 0.0
    for t in range(most + 1):
        if x >= 0.5:
            return t
        x, v = move(x, v, policy(x, v))
    return None


def swing(x: float, v: float) -> int:
    """Push in the direction in which the car is moving."""
    return 1 if v >= 0 else -1


def shaped(rewards: np.ndarray, potentials: np.ndarray, gamma: float) -> np.ndarray:
    """The rewards, (T,), with a hint for each step:
    how much the potential, (T + 1,), has grown."""
    return rewards + gamma * potentials[1:] - potentials[:-1]


# Ready to use:
def move(x: float, v: float, push: int) -> tuple[float, float]:
    """The place and the speed after one step.

    The valley is at -0.52, and a wall stands at -1.2.
    """
    v = float(np.clip(v + 0.001 * push - 0.0025 * np.cos(3 * x), -0.07, 0.07))
    x = float(np.clip(x + v, -1.2, 0.6))
    return x, 0.0 if x == -1.2 else v

from collections.abc import Callable

import numpy as np


def choose(Q: np.ndarray, s: int, eps: float, rng: np.random.Generator) -> int:
    """The best action in state s, or a random one with the probability eps.

    Q: (S, A).
    """
    ...


def update(
    Q: np.ndarray, s: int, a: int, r: float, t: int, done: bool, lr: float, gamma: float
) -> None:
    """Moves Q[s, a] towards what a step with the reward r into state t says.

    Changes Q in place.
    """
    ...


def learn(
    play: Callable,
    start: int,
    S: int,
    A: int,
    games: int,
    lr: float,
    gamma: float,
    eps: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """The table (S, A) after so many games.

    play(s, a, rng) returns the next state, the reward and whether it ended.
    """
    ...

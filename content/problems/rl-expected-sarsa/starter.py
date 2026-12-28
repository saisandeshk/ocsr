from collections.abc import Callable

import numpy as np

from _load import load_solution

choose = load_solution("rl-alignment-tabular-q-learning").choose
sarsa = load_solution("rl-sarsa-control").sarsa
cliff = load_solution("rl-sarsa-control").cliff
earn = load_solution("rl-sarsa-control").earn


def worth(row: np.ndarray, eps: float) -> float:
    """What a state brings on average, if one errs with the probability eps.

    row: the action values, (A,).
    """
    ...


def expected_sarsa(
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

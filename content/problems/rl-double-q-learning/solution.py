from collections.abc import Callable

import numpy as np

from _load import load_solution

choose = load_solution("rl-alignment-tabular-q-learning").choose
learn = load_solution("rl-alignment-tabular-q-learning").learn


def update(
    chooser: np.ndarray,
    judge: np.ndarray,
    s: int,
    a: int,
    r: float,
    t: int,
    done: bool,
    lr: float,
    gamma: float,
) -> None:
    """One step of learning for chooser, (S, A), in place.

    It picks the best next action, and judge says its worth.
    """
    later = 0.0 if done else gamma * judge[t, chooser[t].argmax()]
    chooser[s, a] += lr * (r + later - chooser[s, a])


def double_q(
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
    """The mean of the two tables, (S, A), after so many games.
    play(s, a, rng) returns the next state, the reward
    and whether it ended."""
    one, two = np.zeros((S, A)), np.zeros((S, A))
    for _ in range(games):
        s, done = start, False
        while not done:
            a = choose(one + two, s, eps, rng)
            t, r, done = play(s, a, rng)
            chooser, judge = (one, two) if rng.random() < 0.5 else (two, one)
            update(chooser, judge, s, a, r, t, done, lr, gamma)
            s = t
    return (one + two) / 2


# Ready to use:


def q_learning(*args) -> np.ndarray:
    """The table of Q-learning, for the same arguments as double_q."""
    return learn(*args)


def hall(s: int, a: int, rng: np.random.Generator) -> tuple[int, float, bool]:
    """State 0 is the door, where action 0 goes home.

    State 1 is the hall, with a machine for each action.
    """
    if s == 0:
        return 1, 0.0, a == 0
    return 1, rng.normal(-0.1, 1.0), True

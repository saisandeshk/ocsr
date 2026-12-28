from collections.abc import Callable

import numpy as np


def step(
    theta: np.ndarray,
    V: np.ndarray,
    s: int,
    a: int,
    r: float,
    t: int,
    done: bool,
    lr_actor: float,
    lr_critic: float,
    gamma: float,
) -> float:
    """Changes the scores theta, (S, A), and the values V, (S,),
    in place after one step. Returns the surprise."""
    surprise = r + (0.0 if done else gamma * V[t]) - V[s]
    towards = -softmax(theta[s])
    towards[a] += 1
    V[s] += lr_critic * surprise
    theta[s] += lr_actor * surprise * towards
    return float(surprise)


def learn(
    play: Callable,
    start: int,
    S: int,
    A: int,
    games: int,
    lr_actor: float,
    lr_critic: float,
    gamma: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, list[int]]:
    """The scores (S, A), the values (S,) and the number of steps of each game."""
    theta, V, lengths = np.zeros((S, A)), np.zeros(S), []
    for _ in range(games):
        s, done, n = start, False, 0
        while not done:
            a = draw(theta[s], rng)
            t, r, done = play(s, a, rng)
            step(theta, V, s, a, r, t, done, lr_actor, lr_critic, gamma)
            s, n = t, n + 1
        lengths.append(n)
    return theta, V, lengths


# Ready to use:


def softmax(scores: np.ndarray) -> np.ndarray:
    """Probabilities from the scores of one state, (A,)."""
    p = np.exp(scores - scores.max())
    return p / p.sum()


def draw(scores: np.ndarray, rng: np.random.Generator) -> int:
    """An action, drawn with the probabilities softmax(scores)."""
    return int(
        np.searchsorted(np.cumsum(softmax(scores))[:-1], rng.random(), side="right")
    )


def corridor(s: int, a: int, rng: np.random.Generator) -> tuple[int, float, bool]:
    """Squares 0 to 5.

    Action 1 goes right, 0 left, and one step in five goes the other way.
    """
    step = 1 if a == 1 else -1
    t = max(0, s + (step if rng.random() < 0.8 else -step))
    return t, 1.0 if t == 5 else -0.02, t == 5

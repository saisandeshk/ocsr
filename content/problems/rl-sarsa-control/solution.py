from collections.abc import Callable

import numpy as np

from _load import load_solution

choose = load_solution("rl-alignment-tabular-q-learning").choose
learn = load_solution("rl-alignment-tabular-q-learning").learn


def update(
    Q: np.ndarray,
    s: int,
    a: int,
    r: float,
    t: int,
    b: int,
    done: bool,
    lr: float,
    gamma: float,
) -> None:
    """Moves Q[s, a] towards what the step says, if the action b follows in state t.

    Changes Q, (S, A), in place.
    """
    later = 0.0 if done else gamma * Q[t, b]
    Q[s, a] += lr * (r + later - Q[s, a])


def sarsa(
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
    Q = np.zeros((S, A))
    for _ in range(games):
        s, done = start, False
        a = choose(Q, s, eps, rng)
        while not done:
            t, r, done = play(s, a, rng)
            b = 0 if done else choose(Q, t, eps, rng)
            update(Q, s, a, r, t, b, done, lr, gamma)
            s, a = t, b
    return Q


# Ready to use:


def q_learning(*args) -> np.ndarray:
    """The table of Q-learning, for the same arguments as sarsa."""
    return learn(*args)


def cliff(s: int, a: int, rng: np.random.Generator) -> tuple[int, float, bool]:
    """Four rows of eight squares, numbered row by row.

    Actions: up, right, down, left. Below lies the cliff.
    """
    y, x = divmod(s, 8)
    y = min(3, max(0, y + (-1, 0, 1, 0)[a]))
    x = min(7, max(0, x + (0, 1, 0, -1)[a]))
    if y == 3 and 0 < x < 7:
        return 24, -100.0, False
    return y * 8 + x, -1.0, (y, x) == (3, 7)


def route(Q: np.ndarray) -> str:
    """The way of the best actions, drawn with arrows."""
    squares, s = [*"." * 24, "S", *"#" * 6, "G"], 24
    for _ in range(32):
        a = int(Q[s].argmax())
        squares[s] = squares[s] if s == 24 else "^>v<"[a]
        s, _, done = cliff(s, a, None)
        if done:
            break
    return "\n".join("".join(squares[i : i + 8]) for i in range(0, 32, 8))


def earn(
    Q: np.ndarray, eps: float, rng: np.random.Generator, games: int = 1000
) -> float:
    """The mean sum of rewards on the cliff with this table, without learning.

    After 100 steps a game is broken off.
    """
    total = 0.0
    for _ in range(games):
        s = 24
        for _ in range(100):
            s, r, done = cliff(s, choose(Q, s, eps, rng), rng)
            total += r
            if done:
                break
    return total / games

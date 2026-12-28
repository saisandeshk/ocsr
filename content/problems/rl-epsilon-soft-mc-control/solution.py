from collections.abc import Callable

import numpy as np

from _load import load_solution

choose = load_solution("rl-alignment-tabular-q-learning").choose


def play(
    step: Callable, Q: np.ndarray, eps: float, rng: np.random.Generator
) -> list[tuple[int, int, float]]:
    """One game from state 0 to its end, as a list of (state, action, reward).

    Q: (S, A).
    """
    game, s, over = [], 0, False
    while not over:
        a = choose(Q, s, eps, rng)
        t, r, over = step(s, a, rng)
        game.append((s, a, r))
        s = t
    return game


def improve(
    Q: np.ndarray, N: np.ndarray, game: list[tuple[int, int, float]], gamma: float
) -> None:
    """Mixes what came after each move of a game into the means Q, (S, A),
    and counts it in N, (S, A)."""
    came = 0.0
    for s, a, r in reversed(game):
        came = r + gamma * came
        N[s, a] += 1
        Q[s, a] += (came - Q[s, a]) / N[s, a]


def learn(
    step: Callable,
    S: int,
    A: int,
    games: int,
    eps: float,
    gamma: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """The means (S, A) after so many games.

    step(s, a, rng) returns the next state, the reward and if it is over.
    """
    Q, N = np.zeros((S, A)), np.zeros((S, A))
    for _ in range(games):
        improve(Q, N, play(step, Q, eps, rng), gamma)
    return Q


# Ready to use:


def roll(total: int, action: int, rng: np.random.Generator) -> tuple[int, float, bool]:
    """Action 0 stops and wins the total.

    Action 1 rolls a die and adds it, and above 12 all is lost.
    """
    if action == 0:
        return total, float(total), True
    total += int(rng.integers(1, 7))
    return (0, 0.0, True) if total > 12 else (total, 0.0, False)

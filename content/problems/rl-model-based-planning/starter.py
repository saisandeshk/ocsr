from collections.abc import Callable

import numpy as np

from _load import load_solution

update = load_solution("rl-alignment-tabular-q-learning").update


def dyna_q(
    play: Callable, start: int, S: int, A: int, games: int, planning: int,
    lr: float, gamma: float, eps: float, rng: np.random.Generator,
) -> tuple[np.ndarray, list[int]]:
    """The table (S, A) and the number of real steps of each game.

    play(s, a) returns (t, r, done).
    """
    ...


# Ready to use:


def pick(Q: np.ndarray, s: int, eps: float, rng: np.random.Generator) -> int:
    """A random action with the probability eps, else one of the best,
    drawn if there are several."""
    if rng.random() < eps:
        return int(rng.integers(Q.shape[1]))
    return int(rng.choice(np.flatnonzero(Q[s] == Q[s].max())))


MAP = """
.......#G
..#....#.
S.#....#.
..#......
.....#...
.........
""".split()


def maze(s: int, a: int) -> tuple[int, float, bool]:
    """One step on the map: up (0), right (1), down (2) or left (3).

    Walls stop it. Square s is in row s // 9.
    """
    i, j = divmod(s, 9)
    y, x = i + (-1, 0, 1, 0)[a], j + (0, 1, 0, -1)[a]
    if 0 <= y < 6 and 0 <= x < 9 and MAP[y][x] != "#":
        i, j = y, x
    return 9 * i + j, float(MAP[i][j] == "G"), MAP[i][j] == "G"

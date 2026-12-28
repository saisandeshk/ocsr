import numpy as np

Game = list[tuple[int, int, float]]


def weights(games: list[Game], target: np.ndarray, behavior: np.ndarray) -> np.ndarray:
    """How much more probable each game is under the target than under the behavior,
    both (S, A). Returns (N,)."""
    ...


def off_policy(
    games: list[Game], target: np.ndarray, behavior: np.ndarray, gamma: float
) -> tuple[float, float, float]:
    """What the target would win, by the ordinary and by the weighted mean,
    and how many games the logs are worth."""
    ...


# Ready to use:


def walk(steps: int, policy: np.ndarray, rng: np.random.Generator) -> Game:
    """A game in a corridor of five squares, from the left end.

    Action 1 goes right. The last square pays 1.
    """
    s, game = 0, []
    for _ in range(steps):
        a = int(rng.random() < policy[s, 1])
        t = min(4, max(0, s + (1 if a else -1)))
        game.append((s, a, float(t == 4)))
        s = t
    return game

import numpy as np

Game = list[tuple[int, int, float]]


def weights(games: list[Game], target: np.ndarray, behavior: np.ndarray) -> np.ndarray:
    """How much more probable each game is under the target than under the behavior,
    both (S, A). Returns (N,)."""
    ratio = target / np.where(
        behavior > 0, behavior, 1.0
    )  # an action without probability is in no game
    return np.array([np.prod([ratio[s, a] for s, a, _ in game]) for game in games])


def off_policy(
    games: list[Game], target: np.ndarray, behavior: np.ndarray, gamma: float
) -> tuple[float, float, float]:
    """What the target would win, by the ordinary and by the weighted mean,
    and how many games the logs are worth."""
    w = weights(games, target, behavior)
    won = np.array(
        [sum(gamma**t * r for t, (_, _, r) in enumerate(game)) for game in games]
    )
    if not w.any():
        return 0.0, float("nan"), 0.0
    return (
        float((w * won).mean()),
        float((w * won).sum() / w.sum()),
        float(w.sum() ** 2 / (w**2).sum()),
    )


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

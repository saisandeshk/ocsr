import numpy as np

Game = list[tuple[int, float]]


def surprises(game: Game, V: np.ndarray, gamma: float) -> np.ndarray:
    """For each step, what came and is expected now,
    minus what was expected before, (T,). A step: (state, reward)."""
    states, rewards = zip(*game)
    now = V[list(states)]
    return np.array(rewards) + gamma * np.append(now[1:], 0.0) - now


def learn_by_steps(
    games: list[Game], start: np.ndarray, lr: float, gamma: float
) -> np.ndarray:
    """The table of guesses, (S,), corrected after every step by its surprise."""
    V = start.astype(float)
    for game in games:
        for i, (s, r) in enumerate(game):
            later = V[game[i + 1][0]] if i + 1 < len(game) else 0.0
            V[s] += lr * (r + gamma * later - V[s])
    return V


def learn_by_ends(
    games: list[Game], start: np.ndarray, lr: float, gamma: float
) -> np.ndarray:
    """The table of guesses, (S,), corrected after each game by what really came."""
    V = start.astype(float)
    for game in games:
        returns, later = [], 0.0
        for _, r in reversed(game):
            later = r + gamma * later
            returns.append(later)
        for (s, _), value in zip(game, reversed(returns)):
            V[s] += lr * (value - V[s])
    return V

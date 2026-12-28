import math
from collections.abc import Callable, Sequence

import numpy as np


def errors(seen: np.ndarray, rate: float) -> np.ndarray:
    """How wrong the guess was at each visit of a place, (T,),
    if (T, D) was seen and the guess learns with this rate."""
    guess, found = np.zeros(seen.shape[1]), []
    for x in seen:
        found.append(np.mean((x - guess) ** 2))
        guess = guess + rate * (x - guess)
    return np.array(found)


def progress(errors: Sequence[float], k: int) -> float:
    """How much the mean of k errors has fallen from the last but one group
    of k to the last."""
    if len(errors) < 2 * k:
        return math.inf
    return float(np.mean(errors[-2 * k : -k]) - np.mean(errors[-k:]))


def explore(
    places: dict[str, Callable[[int], np.ndarray]],
    visits: int,
    rate: float,
    k: int,
    by: str,
) -> dict[str, int]:
    """How often an agent goes to each place that seeks "surprise" or "progress"."""
    guess, found = dict.fromkeys(places, 0.0), {name: [] for name in places}

    def reward(name: str) -> float:
        if by == "progress":
            return progress(found[name], k)
        return found[name][-1] if found[name] else math.inf

    for _ in range(visits):
        name = max(places, key=reward)
        x = places[name](len(found[name]))
        found[name].append(float(np.mean((x - guess[name]) ** 2)))
        guess[name] = guess[name] + rate * (x - guess[name])
    return {name: len(list_) for name, list_ in found.items()}

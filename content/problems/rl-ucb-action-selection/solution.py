import math
from collections.abc import Callable


def ucb1(pull: Callable[[int], float], arms: int, rounds: int) -> list[int]:
    """The arms that are pulled in this many rounds: each one once,
    then always the one with the largest index.

    pull(arm) pulls an arm and returns its reward.
    """
    counts, totals = [0] * arms, [0.0] * arms
    pulled = []
    for t in range(rounds):

        def index(arm: int) -> float:
            return totals[arm] / counts[arm] + math.sqrt(2 * math.log(t) / counts[arm])

        arm = t if t < arms else max(range(arms), key=index)
        totals[arm] += pull(arm)
        counts[arm] += 1
        pulled.append(arm)
    return pulled

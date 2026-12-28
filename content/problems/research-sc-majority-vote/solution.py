import math

import numpy as np


def vote(answers: list) -> tuple:
    """The most frequent answer and its share of the votes. None is no vote."""
    votes = [a for a in answers if a is not None]
    if not votes:
        return None, 0.0
    best = max(votes, key=votes.count)
    return best, votes.count(best) / len(votes)


def chance_right(right: float, wrong: list[float], n: int) -> float:
    """The probability that in n attempts the right answer comes up more often
    than each wrong one.

    right: its probability in one attempt. wrong: the probability of each wrong answer.
    """
    total = 0.0
    for r in range(1, n + 1):
        ways = np.zeros(n - r + 1)
        ways[0] = 1.0
        for q in wrong:
            ways = np.convolve(ways, [q**c / math.factorial(c) for c in range(r)])[
                : n - r + 1
            ]
        total += right**r / math.factorial(r) * ways[n - r]
    return float(total * math.factorial(n))

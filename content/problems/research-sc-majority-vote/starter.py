import math

import numpy as np


def vote(answers: list) -> tuple:
    """The most frequent answer and its share of the votes. None is no vote."""
    ...


def chance_right(right: float, wrong: list[float], n: int) -> float:
    """The probability that in n attempts the right answer comes up more often
    than each wrong one.

    right: its probability in one attempt. wrong: the probability of each wrong answer.
    """
    ...

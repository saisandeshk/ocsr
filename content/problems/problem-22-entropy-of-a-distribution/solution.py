import heapq

import numpy as np


def questions(p: np.ndarray) -> float:
    """How many yes-or-no questions the best plan needs on average.

    p: (K,), the probabilities of the cases.
    """
    groups = [float(x) for x in p if x > 0]
    heapq.heapify(groups)
    total = 0.0
    while len(groups) > 1:
        both = heapq.heappop(groups) + heapq.heappop(groups)
        total += both
        heapq.heappush(groups, both)
    return total

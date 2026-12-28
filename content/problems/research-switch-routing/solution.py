import heapq

import numpy as np


def assign(scores: np.ndarray, seats: int) -> np.ndarray:
    """The number of the expert for each word, or -1, (N,).
    Words that are turned down try their next choice.

    scores: (N, E), how much each word and each expert suit each other.
    """
    N, E = scores.shape
    choices = np.argsort(-scores, axis=1)
    tries, waiting = [0] * N, list(range(N))
    seated = [[] for _ in range(E)]
    while waiting:
        word = waiting.pop()
        if tries[word] == E:
            continue
        expert = choices[word, tries[word]]
        tries[word] += 1
        heapq.heappush(seated[expert], (scores[word, expert], word))
        if len(seated[expert]) > seats:
            waiting.append(heapq.heappop(seated[expert])[1])
    result = np.full(N, -1)
    for expert, words in enumerate(seated):
        for _, word in words:
            result[word] = expert
    return result


def dropped(scores: np.ndarray, seats: int) -> float:
    """The share of words without a seat if each may only try its first choice."""
    wanted = np.bincount(scores.argmax(axis=1), minlength=scores.shape[1])
    return float(np.maximum(wanted - seats, 0).sum() / len(scores))

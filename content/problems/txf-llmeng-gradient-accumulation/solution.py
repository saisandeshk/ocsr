import numpy as np


def train(
    w: np.ndarray,
    bites: list[tuple[np.ndarray, int]],
    every: int,
    lr: float,
    limit: float,
) -> tuple[np.ndarray, int]:
    """The weights after all steps, (D,), and the number of steps,
    if each step uses every bites.

    A bite: the sum of the gradients of its tokens, (D,), and how many tokens these are.
    """
    w, steps = w.copy(), 0
    for i in range(0, len(bites), every):
        totals, tokens = zip(*bites[i : i + every])
        g = sum(totals) / sum(tokens)
        length = np.linalg.norm(g)
        if length > limit:
            g = g * limit / length
        w -= lr * g
        steps += 1
    return w, steps

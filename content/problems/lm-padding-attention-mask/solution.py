from collections.abc import Callable

import numpy as np


def generate(
    next_token: Callable[[np.ndarray, np.ndarray], np.ndarray],
    prompts: list[list[int]],
    end: int,
    longest: int,
    pad: int,
) -> list[list[int]]:
    """The answers to all prompts, written side by side, without prompt,
    filler and end token.

    next_token(ids, mask): the next token of each row, (B,),
    for ids and a boolean mask, both (B, T).
    """
    width = max(map(len, prompts))
    ids = np.array([[pad] * (width - len(p)) + p for p in prompts])
    mask = np.array([[False] * (width - len(p)) + [True] * len(p) for p in prompts])
    running = np.ones(len(prompts), dtype=bool)
    answers = [[] for _ in prompts]
    for _ in range(longest):
        new = np.where(running, next_token(ids, mask), pad)
        running = running & (new != end)
        for row in np.flatnonzero(running):
            answers[row].append(int(new[row]))
        if not running.any():
            break
        ids = np.column_stack([ids, np.where(running, new, pad)])
        mask = np.column_stack([mask, running])
    return answers

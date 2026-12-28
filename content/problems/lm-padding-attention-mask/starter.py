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
    ...

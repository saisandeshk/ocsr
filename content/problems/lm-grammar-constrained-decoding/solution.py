from collections.abc import Hashable

import numpy as np


def advance(
    transitions: dict[tuple[Hashable, str], Hashable], state: Hashable, token: str
) -> Hashable | None:
    """The state after all characters of the token,
    or None if one of them is not allowed."""
    for char in token:
        state = transitions.get((state, char))
        if state is None:
            return None
    return state


def allowed_token_ids(
    transitions: dict[tuple[Hashable, str], Hashable], state: Hashable, vocab: list[str]
) -> list[int]:
    """The indexes of all tokens that can come next in this state,
    from small to large."""
    return [
        i
        for i, token in enumerate(vocab)
        if token and advance(transitions, state, token) is not None
    ]


def mask_logits(logits: np.ndarray, allowed: list[int]) -> np.ndarray:
    """The scores, with -inf in all places that are not allowed.

    logits: (V,). Returns (V,).
    """
    out = np.full(len(logits), -np.inf)
    out[allowed] = logits[allowed]
    return out

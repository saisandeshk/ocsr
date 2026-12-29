import hashlib
from collections.abc import Callable

import numpy as np


def play(scheme: Callable, adversary: Callable, rng: np.random.Generator) -> bool:
    """One game with a new key and a new bit. True if the adversary,
    called with the functions `ask` and `challenge`, returns the bit."""
    ...


def advantage(
    scheme: Callable, adversary: Callable, games: int, rng: np.random.Generator
) -> float:
    """|2w - 1| for the share w of games that the adversary wins:
    0 for a coin, 1 for somebody who always knows."""
    ...


def remember(asks: int) -> Callable:
    """An adversary that has its first message encrypted so many times,
    and says 0 if the challenge gives something that it has seen."""
    ...


# Ready to use:


def with_nonce(bits: int) -> Callable:
    """A scheme for messages of up to 32 bytes. For each one it draws a number
    of so many bits, and returns it with the message under a pad made from it."""

    def scheme(key: bytes, message: bytes, rng: np.random.Generator):
        nonce = int(rng.integers(2**bits))
        pad = hashlib.sha256(key + nonce.to_bytes(8, "big")).digest()
        return nonce, bytes(m ^ p for m, p in zip(message, pad))

    return scheme

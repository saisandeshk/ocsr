import hashlib
from collections.abc import Callable

import numpy as np


def play(scheme: Callable, adversary: Callable, rng: np.random.Generator) -> bool:
    """One game with a new key and a new bit. True if the adversary,
    called with the functions `ask` and `challenge`, returns the bit."""
    key, bit = rng.bytes(16), int(rng.integers(2))
    used = False

    def ask(message: bytes):
        return scheme(key, message, rng)

    def challenge(m0: bytes, m1: bytes):
        nonlocal used
        if used or len(m0) != len(m1):
            raise ValueError("one challenge, with two messages of the same length")
        used = True
        return ask(m1 if bit else m0)

    return bool(adversary(ask, challenge) == bit)


def advantage(
    scheme: Callable, adversary: Callable, games: int, rng: np.random.Generator
) -> float:
    """|2w - 1| for the share w of games that the adversary wins:
    0 for a coin, 1 for somebody who always knows."""
    won = sum(play(scheme, adversary, rng) for _ in range(games))
    return abs(2 * won / games - 1)


def remember(asks: int) -> Callable:
    """An adversary that has its first message encrypted so many times,
    and says 0 if the challenge gives something that it has seen."""

    def adversary(ask: Callable, challenge: Callable) -> int:
        seen = [ask(b"stay") for _ in range(asks)]
        return 0 if challenge(b"stay", b"move") in seen else 1

    return adversary


# Ready to use:


def with_nonce(bits: int) -> Callable:
    """A scheme for messages of up to 32 bytes. For each one it draws a number
    of so many bits, and returns it with the message under a pad made from it."""

    def scheme(key: bytes, message: bytes, rng: np.random.Generator):
        nonce = int(rng.integers(2**bits))
        pad = hashlib.sha256(key + nonce.to_bytes(8, "big")).digest()
        return nonce, bytes(m ^ p for m, p in zip(message, pad))

    return scheme

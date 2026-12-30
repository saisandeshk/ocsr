import numpy as np


def channel_beliefs(received: np.ndarray, f: float) -> np.ndarray:
    """
    received: shape (n,), zeros and ones. f: the probability that a bit flips
    returns: shape (n,), the belief in each bit
    """
    ...


def from_checks(messages: np.ndarray) -> np.ndarray:
    """
    messages: shape (m, d), row c has the beliefs in the d bits of check c
    returns: shape (m, d), what each check says about each of its bits
    """
    ...


def decode(
    checks: np.ndarray, beliefs: np.ndarray, rounds: int
) -> tuple[np.ndarray, np.ndarray, int]:
    """
    checks: shape (m, d), row c has the numbers of the bits in check c
    beliefs: shape (n,), what the channel says about each bit
    returns: the bits, (n,), the final beliefs, (n,), and the number of rounds
    """
    ...


# Ready to use:


def random_checks(n: int, rng: np.random.Generator) -> np.ndarray:
    """
    n: the number of bits, a multiple of 6
    returns: shape (n // 2, 6), checks of six bits, with each bit in three of them
    """
    return np.concatenate([rng.permutation(n).reshape(-1, 6) for _ in range(3)])

import numpy as np


def channel_beliefs(received: np.ndarray, f: float) -> np.ndarray:
    return (1 - 2.0 * received) * np.log((1 - f) / f)


def both(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """returns: the belief in the sum of two bits, from the beliefs in each"""
    smaller = np.sign(a) * np.sign(b) * np.minimum(abs(a), abs(b))
    return smaller + np.log1p(np.exp(-abs(a + b))) - np.log1p(np.exp(-abs(a - b)))


def from_checks(messages: np.ndarray) -> np.ndarray:
    before, after = np.full((2, *messages.shape), 1e300)
    for j in range(1, messages.shape[1]):
        before[:, j] = both(before[:, j - 1], messages[:, j - 1])
        after[:, -j - 1] = both(after[:, -j], messages[:, -j])
    return both(before, after)


def decode(
    checks: np.ndarray, beliefs: np.ndarray, rounds: int
) -> tuple[np.ndarray, np.ndarray, int]:
    to_checks, total = beliefs[checks], beliefs.copy()
    for done in range(rounds + 1):
        word = (total < 0).astype(int)
        if done == rounds or not (word[checks].sum(axis=1) % 2).any():
            return word, total, done
        answers = from_checks(to_checks)
        total = beliefs + np.bincount(checks.ravel(), answers.ravel(), len(beliefs))
        to_checks = total[checks] - answers


# Ready to use:


def random_checks(n: int, rng: np.random.Generator) -> np.ndarray:
    """
    n: the number of bits, a multiple of 6
    returns: shape (n // 2, 6), checks of six bits, with each bit in three of them
    """
    return np.concatenate([rng.permutation(n).reshape(-1, 6) for _ in range(3)])

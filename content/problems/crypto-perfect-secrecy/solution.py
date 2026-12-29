from collections import Counter
from collections.abc import Callable, Hashable
from fractions import Fraction
from itertools import combinations


def ciphertexts(encrypt: Callable, keys: list, message) -> dict[Hashable, Fraction]:
    """Each coded text that can come out for this message, with its chance,
    if every entry of `keys` is drawn with the same chance."""
    counts = Counter(encrypt(key, message) for key in keys)
    return {c: Fraction(n, len(keys)) for c, n in counts.items()}


def distance(a: dict, b: dict) -> Fraction:
    """Half the sum of all differences between two dictionaries of chances."""
    return sum((abs(a.get(c, 0) - b.get(c, 0)) for c in a | b), Fraction(0)) / 2


def leak(encrypt: Callable, keys: list, messages: list) -> Fraction:
    """The largest distance between the coded texts of two messages:
    0 if they say nothing, 1 if two messages can always be told apart."""
    chances = [ciphertexts(encrypt, keys, m) for m in messages]
    return max(
        (distance(a, b) for a, b in combinations(chances, 2)), default=Fraction(0)
    )

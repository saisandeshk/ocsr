from collections.abc import Callable, Hashable
from fractions import Fraction


def ciphertexts(encrypt: Callable, keys: list, message) -> dict[Hashable, Fraction]:
    """Each coded text that can come out for this message, with its chance,
    if every entry of `keys` is drawn with the same chance."""
    ...


def leak(encrypt: Callable, keys: list, messages: list) -> Fraction:
    """The largest distance between the coded texts of two messages:
    0 if they say nothing, 1 if two messages can always be told apart."""
    ...

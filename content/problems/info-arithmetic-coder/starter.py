from collections.abc import Callable, Iterable
from fractions import Fraction

Model = Callable[[list[int]], list[int]]


def interval(symbols: Iterable[int], model: Model) -> tuple[Fraction, Fraction]:
    """returns: where the interval of this message begins, and how wide it is"""
    ...


def encode(symbols: Iterable[int], model: Model) -> list[int]:
    """returns: zeros and ones, at most 2 more than the surprise of the message"""
    ...


def decode(bits: Iterable[int], count: int, model: Model) -> list[int]:
    """
    bits: what encode has returned, and possibly more behind it
    returns: the first count symbols of the message
    """
    ...


# Ready to use:


def counting(k: int, n: int) -> Model:
    """A model of n symbols that learns: it counts what has followed the last k symbols.

    returns: a new model, for one message
    """
    seen, table = 0, {}

    def model(past: list[int]) -> list[int]:
        nonlocal seen
        for i in range(seen, len(past)):
            weights = table.setdefault(tuple(past[max(0, i - k) : i]), [1] * n)
            weights[past[i]] += 2
        seen = len(past)
        return table.get(tuple(past[max(0, seen - k) :]), [1] * n)

    return model

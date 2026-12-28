from collections.abc import Iterable


def sift_down(h: list, i: int) -> int:
    """Let the value at place i sink until none of its children is smaller.

    The number of swaps.
    """
    ...


def heapify(h: list) -> int:
    """Turn a list into a heap in place. The number of swaps."""
    ...


def largest(stream: Iterable, k: int) -> list:
    """The k largest values of a stream in descending order,
    with never more than k of them kept."""
    ...

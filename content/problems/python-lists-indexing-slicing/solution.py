from collections.abc import Sequence


def split_end(items: Sequence, k: int) -> tuple[Sequence, Sequence]:
    """Everything but the last k items, and the last k items."""
    if k < 0:
        raise ValueError(f"k is {k}")
    border = max(len(items) - k, 0)
    return items[:border], items[border:]


def page(items: Sequence, number: int, size: int) -> Sequence:
    """Page `number`, counted from 1, with `size` items on each page.

    Raises an IndexError if there is no such page.
    """
    start = (number - 1) * size
    if number < 1 or number > 1 and start >= len(items):
        raise IndexError(f"there is no page {number}")
    return items[start : start + size]

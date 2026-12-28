from collections.abc import Sequence


def split_end(items: Sequence, k: int) -> tuple[Sequence, Sequence]:
    """Everything but the last k items, and the last k items."""
    ...


def page(items: Sequence, number: int, size: int) -> Sequence:
    """Page `number`, counted from 1, with `size` items on each page.

    Raises an IndexError if there is no such page.
    """
    ...

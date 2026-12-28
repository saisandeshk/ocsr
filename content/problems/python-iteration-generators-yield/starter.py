from collections.abc import Iterable, Iterator


def batches(items: Iterable, size: int, drop_last: bool = False) -> Iterator[list]:
    """Hands out lists of size items, one after the other,
    and reads no further than it has to."""
    ...

from collections.abc import Iterable, Iterator


def batches(items: Iterable, size: int, drop_last: bool = False) -> Iterator[list]:
    """Hands out lists of size items, one after the other,
    and reads no further than it has to."""
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []  # a new one: the old one belongs to whoever got it
    if batch and not drop_last:
        yield batch

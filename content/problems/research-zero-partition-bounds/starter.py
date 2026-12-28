def partition_bounds(total: int, N: int, rank: int) -> tuple[int, int]:
    """The range (start, end) of a rank, end not included,
    if total numbers are spread over N ranks."""
    ...


def owner_of(index: int, total: int, N: int) -> int:
    """The rank whose range holds the number at index."""
    ...

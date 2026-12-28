def partition_bounds(total: int, N: int, rank: int) -> tuple[int, int]:
    """The range (start, end) of a rank, end not included,
    if total numbers are spread over N ranks."""
    q, extra = divmod(total, N)

    def start(r: int) -> int:
        return r * q + min(r, extra)

    return start(rank), start(rank + 1)


def owner_of(index: int, total: int, N: int) -> int:
    """The rank whose range holds the number at index."""
    q, extra = divmod(total, N)
    border = extra * (q + 1)  # up to here, the ranges have one number more
    if index < border:
        return index // (q + 1)
    return extra + (index - border) // q

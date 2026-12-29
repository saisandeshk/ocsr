from itertools import islice


def assign(
    partitions: int, members: list[str], before: dict[str, list[int]]
) -> dict[str, list[int]]:
    """An even distribution in which as few partitions as possible change hands."""
    ...

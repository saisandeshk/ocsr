from collections.abc import Iterable


def mark(memory: list[int], blocks: dict[int, int], roots: Iterable[int]) -> set[int]:
    """
    memory: one integer for each word
    blocks: the length of each block in words, by its first address
    returns: the first addresses of all blocks that can be reached from the roots
    """
    ...


def collect(memory: list[int], blocks: dict[int, int], roots: Iterable[int]) -> int:
    """
    Removes all blocks that cannot be reached from blocks.
    returns: how many words they had
    """
    ...

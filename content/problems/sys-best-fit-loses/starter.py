class Heap:
    """The addresses 0 to size - 1, given out in blocks."""

    def __init__(self, size: int, policy: str) -> None:
        """policy: "first", "best" or "worst" """
        ...

    def malloc(self, n: int) -> int | None:
        """returns: the address of a block of n bytes, or None if no hole fits"""
        ...

    def free(self, address: int) -> None:
        ...

    def holes(self) -> list[tuple[int, int]]:
        """returns: (address, length) of each hole, sorted by address"""
        ...


def decide(size: int, sizes: list[int], winner: str, loser: str) -> list[int] | None:
    """
    sizes: the sizes that a program may ask for, in the order in which they are tried
    returns: the shortest program that works with the policy winner and whose last
        malloc fails with the policy loser. n is malloc(n), -k frees the k-th block
    """
    ...

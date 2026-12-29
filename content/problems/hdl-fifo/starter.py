class Fifo:
    """A queue in hardware: a memory and two pointers, which are all that it remembers.

    Each pointer goes from 0 to 2 * depth - 1 and then begins again.
    """

    def __init__(self, depth: int):
        """An empty queue for so many words. The depth is a power of two."""
        ...

    def empty(self) -> bool:
        """Whether there is nothing to take."""
        ...

    def full(self) -> bool:
        """Whether there is no room for another word."""
        ...

    def tick(self, push: object = None, pop: bool = False) -> tuple[bool, object]:
        """One tick of the clock, at which a word may come and another one may go.

        Returns whether the word was stored, and the word that was taken or None.
        """
        ...


def smallest_depth(pushes: list[bool], pops: list[bool]) -> int:
    """The smallest depth of a queue that stores every word of a pattern.

    pushes, pops: for each tick, whether a word comes, and whether one is asked for.
    """
    ...

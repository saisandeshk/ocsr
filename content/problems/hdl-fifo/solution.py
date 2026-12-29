class Fifo:
    """A queue in hardware: a memory and two pointers, which are all that it remembers.

    Each pointer goes from 0 to 2 * depth - 1 and then begins again.
    """

    def __init__(self, depth: int):
        """An empty queue for so many words. The depth is a power of two."""
        if depth < 1 or depth & (depth - 1):
            raise ValueError("the depth must be a power of two")
        self.memory = [None] * depth
        self.write = 0
        self.read = 0

    def empty(self) -> bool:
        """Whether there is nothing to take."""
        return self.write == self.read

    def full(self) -> bool:
        """Whether there is no room for another word."""
        return self.write == self.read ^ len(self.memory)

    def tick(self, push: object = None, pop: bool = False) -> tuple[bool, object]:
        """One tick of the clock, at which a word may come and another one may go.

        Returns whether the word was stored, and the word that was taken or None.
        """
        depth = len(self.memory)
        store = push is not None and not self.full()
        take = pop and not self.empty()
        word = self.memory[self.read % depth] if take else None
        if store:
            self.memory[self.write % depth] = push
        self.write = (self.write + store) % (2 * depth)
        self.read = (self.read + take) % (2 * depth)
        return store, word


def smallest_depth(pushes: list[bool], pops: list[bool]) -> int:
    """The smallest depth of a queue that stores every word of a pattern.

    pushes, pops: for each tick, whether a word comes, and whether one is asked for.
    """
    depth = 1
    while True:
        fifo = Fifo(depth)
        ticks = [(p, fifo.tick(0 if p else None, q)[0]) for p, q in zip(pushes, pops)]
        if all(stored for came, stored in ticks if came):
            return depth
        depth *= 2

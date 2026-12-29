import random


def to_gray(n: int) -> int:
    """The Gray code of a number: from n to n + 1, a single bit changes."""
    return n ^ n >> 1


def from_gray(code: int) -> int:
    """The number that has this Gray code."""
    n = 0
    while code:
        n ^= code
        code >>= 1
    return n


class AsyncFifo:
    """A queue whose two sides have clocks that know nothing of each other."""

    def __init__(self, depth: int, to_reader: "Wires", to_writer: "Wires"):
        """An empty queue for so many words, a power of two of at least 2.

        Over to_reader the write pointer is sent, over to_writer the read pointer.
        """
        self.memory = [None] * depth
        self.write = self.read = 0
        self.to_reader, self.to_writer = to_reader, to_writer
        self.write_seen = [0, 0]  # by the reader: just caught, and settled
        self.read_seen = [0, 0]  # by the writer

    def available(self) -> int:
        """How many words the reader can count on, by what it sees."""
        return (from_gray(self.write_seen[1]) - self.read) % (2 * len(self.memory))

    def room(self) -> int:
        """How many free places the writer can count on, by what it sees."""
        depth = len(self.memory)
        return depth - (self.write - from_gray(self.read_seen[1])) % (2 * depth)

    def write_tick(self, word: object = None) -> bool:
        """One tick of the writer's clock. Returns whether the word was stored."""
        depth = len(self.memory)
        store = word is not None and self.room() > 0
        self.read_seen = [self.to_writer.catch(), self.read_seen[0]]
        if store:
            self.memory[self.write % depth] = word
            self.write = (self.write + 1) % (2 * depth)
        self.to_reader.drive(to_gray(self.write))
        return store

    def read_tick(self, pop: bool = True) -> object:
        """One tick of the reader's clock. Returns the word that was taken, or None."""
        depth = len(self.memory)
        take = pop and self.available() > 0
        self.write_seen = [self.to_reader.catch(), self.write_seen[0]]
        word = None
        if take:
            word = self.memory[self.read % depth]
            self.read = (self.read + 1) % (2 * depth)
        self.to_writer.drive(to_gray(self.read))
        return word


# Ready to use:


class Wires:
    """A number of several bits on its way into the part with the other clock."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.old = self.new = 0

    def drive(self, number: int) -> None:
        """One side puts its number on the wires, at each of its ticks."""
        self.old, self.new = self.new, number

    def catch(self) -> int:
        """What the other side gets at its tick. If the number has changed at the last
        tick of the sender, each bit is the old or the new one, as chance will have it.
        """
        got = self.old ^ (self.old ^ self.new) & self.rng.getrandbits(32)
        self.old = self.new
        return got

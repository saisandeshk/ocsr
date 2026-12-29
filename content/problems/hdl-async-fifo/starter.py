import random


def to_gray(n: int) -> int:
    """The Gray code of a number: from n to n + 1, a single bit changes."""
    ...


def from_gray(code: int) -> int:
    """The number that has this Gray code."""
    ...


class AsyncFifo:
    """A queue whose two sides have clocks that know nothing of each other."""

    def __init__(self, depth: int, to_reader: "Wires", to_writer: "Wires"):
        """An empty queue for so many words, a power of two of at least 2.

        Over to_reader the write pointer is sent, over to_writer the read pointer.
        """
        ...

    def available(self) -> int:
        """How many words the reader can count on, by what it sees."""
        ...

    def room(self) -> int:
        """How many free places the writer can count on, by what it sees."""
        ...

    def write_tick(self, word: object = None) -> bool:
        """One tick of the writer's clock. Returns whether the word was stored."""
        ...

    def read_tick(self, pop: bool = True) -> object:
        """One tick of the reader's clock. Returns the word that was taken, or None."""
        ...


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

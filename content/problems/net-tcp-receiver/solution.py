class Receiver:
    """The receiving side of a TCP connection."""

    def __init__(self, first: int, room: int):
        self.first, self.room = first, room
        self.ready = bytearray()
        self.passed = 0
        self.early: dict[int, int] = {}

    def receive(self, seq: int, data: bytes) -> tuple[int, int]:
        """Takes a segment. Returns the next number waited for, and the window."""
        begin = self.passed + _distance(self.first + self.passed, seq)
        end = self.passed + self.room - len(self.ready)
        for place in range(max(begin, self.passed), min(begin + len(data), end)):
            self.early[place] = data[place - begin]
        while self.passed in self.early:
            self.ready.append(self.early.pop(self.passed))
            self.passed += 1
        return (self.first + self.passed) % 2**32, self.room - len(self.ready)

    def read(self, n: int) -> bytes:
        """The next bytes of the stream, at most n."""
        found = bytes(self.ready[:n])
        del self.ready[:n]
        return found


def _distance(a, b):
    """How far it is from number a to number b, the shorter way around."""
    return (b - a + 2**31) % 2**32 - 2**31

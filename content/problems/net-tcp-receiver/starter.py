class Receiver:
    """The receiving side of a TCP connection."""

    def __init__(self, first: int, room: int):
        ...

    def receive(self, seq: int, data: bytes) -> tuple[int, int]:
        """Takes a segment. Returns the next number waited for, and the window."""
        ...

    def read(self, n: int) -> bytes:
        """The next bytes of the stream, at most n."""
        ...

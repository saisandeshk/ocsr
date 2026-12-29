from collections.abc import Callable


def patient(read: Callable[[int], bytes], n: int) -> bytes:
    while True:
        try:
            return read(n)
        except InterruptedError:
            pass


def read_exactly(read: Callable[[int], bytes], n: int) -> bytes:
    data = bytearray()
    while len(data) < n and (piece := patient(read, n - len(data))):
        data += piece
    return bytes(data)


class Reader:
    def __init__(self, read: Callable[[int], bytes], size: int = 8192) -> None:
        self.read, self.size = read, size
        self.buffer = bytearray()
        self.ended = False

    def exactly(self, n: int) -> bytes:
        while len(self.buffer) < n and self._more():
            pass
        return self._take(n)

    def line(self, limit: int = 8192) -> bytes:
        searched = 0
        while True:
            at = self.buffer.find(b"\n", searched, limit)
            if at >= 0:
                return self._take(at + 1)
            searched = len(self.buffer)
            if searched >= limit or not self._more():
                return self._take(limit)

    def _more(self) -> bool:
        if not self.ended:
            piece = patient(self.read, self.size)
            self.buffer += piece
            self.ended = not piece
        return not self.ended

    def _take(self, n: int) -> bytes:
        data = bytes(self.buffer[:n])
        del self.buffer[:n]
        return data

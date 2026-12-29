from collections import deque

RED, FREED = 0xFA, 0xFD


class Report(Exception):
    """A mistake that was found: its kind, and the address."""

    def __init__(self, kind: str, address: int):
        super().__init__(f"{kind} at {address}")
        self.kind, self.address = kind, address


def allow(shadow: bytearray, start: int, n: int) -> None:
    """Marks n bytes from a multiple of 8 on as usable, and what is left of the last
    group of 8 as not usable."""
    full, rest = divmod(n, 8)
    marks = bytes(full) + bytes([rest] if rest else [])
    shadow[start // 8 : start // 8 + len(marks)] = marks


def first_bad(shadow: bytearray, start: int, n: int) -> int | None:
    """The first of n addresses from start on that must not be used, or None."""
    for address in range(start, start + n):
        mark = shadow[address // 8]
        if mark in (RED, FREED) or mark and address % 8 >= mark:
            return address
    return None


class Heap:
    """A heap that notices most of the wrong uses of its blocks."""

    def __init__(self, size: int, quarantine: int):
        """A memory of so many bytes, and how many freed blocks have to wait."""
        self.shadow = bytearray([RED]) * (size // 8)
        self.quarantine = quarantine
        self.end = 0
        self.used: dict[int, int] = {}  # where a block begins -> its rounded size
        self.freed: dict[int, int] = {}
        self.waiting: deque[int] = deque()
        self.ready: list[int] = []  # these have left the quarantine

    def malloc(self, n: int) -> int:
        """The address of a block with n usable bytes."""
        size = -(-n // 8) * 8
        address = next((a for a in self.ready if self.freed[a] == size), None)
        if address is None:
            address = self.end + 16
            self.end = address + size
        else:
            self.ready.remove(address)
            del self.freed[address]
        self.used[address] = size
        allow(self.shadow, address, n)
        return address

    def free(self, address: int) -> None:
        """Gives a block back, or raises a Report."""
        if address not in self.used:
            kind = "double-free" if address in self.freed else "bad-free"
            raise Report(kind, address)
        size = self.freed[address] = self.used.pop(address)
        self.shadow[address // 8 : (address + size) // 8] = bytes([FREED]) * (size // 8)
        self.waiting.append(address)
        if len(self.waiting) > self.quarantine:
            self.ready.append(self.waiting.popleft())

    def access(self, address: int, n: int) -> None:
        """Raises a Report if one of these n bytes must not be read or written."""
        bad = first_bad(self.shadow, address, n)
        if bad is not None:
            late = self.shadow[bad // 8] == FREED
            kind = "heap-use-after-free" if late else "heap-buffer-overflow"
            raise Report(kind, bad)

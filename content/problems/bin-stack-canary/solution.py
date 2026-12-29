class Stack:
    """The stack of a program in C, with or without a guard in each frame."""

    def __init__(self, size: int, canary: bytes | None = None):
        """An empty stack in a memory of so many bytes."""
        self.memory = bytearray(size)
        self.canary = canary or b""
        self.top = size  # everything below is free
        self.frames: list[int] = []  # where each frame began

    def call(self, return_to: int, variables: list[tuple[str, int]]) -> dict[str, int]:
        """Makes a frame with these (name, size), and says where each one lies."""
        head = self.canary + return_to.to_bytes(8, "little")
        if len(head) + sum(size for _, size in variables) > self.top:
            raise MemoryError("the stack is full")
        self.frames.append(self.top)
        self.top -= len(head)
        self.write(self.top, head)
        if self.canary:
            variables = sorted(variables, key=lambda v: v[1] <= 8)
        places = {}
        for name, size in variables:
            self.top -= size
            places[name] = self.top
        return places

    def _inside(self, address: int, size: int) -> slice:
        """The bytes from an address on, if all of them exist."""
        if address < 0 or address + size > len(self.memory):
            raise IndexError(f"no {size} bytes at {address}")
        return slice(address, address + size)

    def write(self, address: int, data: bytes) -> None:
        """Puts bytes into the memory, whatever is there."""
        self.memory[self._inside(address, len(data))] = data

    def copy_text(self, address: int, text: bytes) -> None:
        """Writes a text up to its first 0, and a 0 behind it."""
        self.write(address, text.split(b"\0")[0] + b"\0")

    def read(self, address: int, size: int) -> bytes:
        """So many bytes from this address on."""
        return bytes(self.memory[self._inside(address, size)])

    def leave(self) -> int:
        """Takes the last frame away. Returns the address to go on at,
        or raises Smashed if the guard has changed."""
        self.top = self.frames.pop()
        guard = len(self.canary)
        if self.read(self.top - 8 - guard, guard) != self.canary:
            raise Smashed("*** stack smashing detected ***")
        return int.from_bytes(self.read(self.top - 8, 8), "little")


# Ready to use:


class Smashed(Exception):
    """The canary has changed: something was written over the end of an array."""

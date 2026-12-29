class Stack:
    """The stack of a program in C, with or without a guard in each frame."""

    def __init__(self, size: int, canary: bytes | None = None):
        """An empty stack in a memory of so many bytes."""
        ...

    def call(self, return_to: int, variables: list[tuple[str, int]]) -> dict[str, int]:
        """Makes a frame with these (name, size), and says where each one lies."""
        ...

    def write(self, address: int, data: bytes) -> None:
        """Puts bytes into the memory, whatever is there."""
        ...

    def copy_text(self, address: int, text: bytes) -> None:
        """Writes a text up to its first 0, and a 0 behind it."""
        ...

    def read(self, address: int, size: int) -> bytes:
        """So many bytes from this address on."""
        ...

    def leave(self) -> int:
        """Takes the last frame away. Returns the address to go on at,
        or raises Smashed if the guard has changed."""
        ...


# Ready to use:


class Smashed(Exception):
    """The canary has changed: something was written over the end of an array."""

def hexdump(data: bytes, start: int = 0) -> str:
    """Lines of 16 bytes: the address, the bytes in hexadecimal, and as letters."""
    ...


def number(data: bytes, at: int, size: int, signed: bool = False) -> int:
    """The whole number of so many bytes at this index, least significant first."""
    ...


def text(data: bytes, at: int) -> bytes:
    """The bytes from this index up to the first 0, without it."""
    ...

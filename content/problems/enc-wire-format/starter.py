def varint(n: int) -> bytes:
    """The number in groups of seven bits, the lowest group first."""
    ...


def zigzag(n: int) -> int:
    """0, -1, 1, -2, 2 become 0, 1, 2, 3, 4."""
    ...


def unzigzag(n: int) -> int:
    """The way back from zigzag."""
    ...


def encode(fields: list[tuple[int, int | bytes]]) -> bytes:
    """The bytes of a message."""
    ...


def decode(data: bytes) -> list[tuple[int, int | bytes]]:
    """The fields of a message with their numbers. Kinds 1 and 5 are left out."""
    ...

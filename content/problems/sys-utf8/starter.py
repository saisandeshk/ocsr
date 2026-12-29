def to_bytes(code: int) -> bytes:
    """The one to four bytes of UTF-8 that write this code point."""
    ...


def to_codes(data: bytes) -> list[int]:
    """The code points that these bytes hold. A ValueError if they are not UTF-8."""
    ...

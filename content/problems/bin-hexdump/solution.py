def hexdump(data: bytes, start: int = 0) -> str:
    """Lines of 16 bytes: the address, the bytes in hexadecimal, and as letters."""
    lines = []
    for at in range(0, len(data), 16):
        row = data[at : at + 16]
        digits = f"{row[:8].hex(' '):<23}  {row[8:].hex(' '):<23}"
        letters = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
        lines.append(f"{start + at:08x}  {digits}  |{letters}|")
    return "\n".join(lines)


def number(data: bytes, at: int, size: int, signed: bool = False) -> int:
    """The whole number of so many bytes at this index, least significant first."""
    if at < 0 or size < 1 or at + size > len(data):
        raise ValueError(f"no {size} bytes at {at}")
    n = sum(b * 256**i for i, b in enumerate(data[at : at + size]))
    if signed and data[at + size - 1] >= 128:
        n -= 256**size
    return n


def text(data: bytes, at: int) -> bytes:
    """The bytes from this index up to the first 0, without it."""
    if not 0 <= at < len(data):
        raise ValueError(f"nothing begins at {at}")
    end = data.find(0, at)
    if end < 0:
        raise ValueError(f"the text at {at} has no end")
    return data[at:end]

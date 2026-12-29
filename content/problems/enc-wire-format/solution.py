def varint(n: int) -> bytes:
    """The number in groups of seven bits, the lowest group first."""
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    out.append(n)
    return bytes(out)


def zigzag(n: int) -> int:
    """0, -1, 1, -2, 2 become 0, 1, 2, 3, 4."""
    return 2 * n if n >= 0 else -2 * n - 1


def unzigzag(n: int) -> int:
    """The way back from zigzag."""
    return -(n + 1) // 2 if n % 2 else n // 2


def encode(fields: list[tuple[int, int | bytes]]) -> bytes:
    """The bytes of a message."""
    out = bytearray()
    for field, value in fields:
        if isinstance(value, int):
            out += varint(field << 3) + varint(value)
        else:
            out += varint(field << 3 | 2) + varint(len(value)) + value
    return bytes(out)


def decode(data: bytes) -> list[tuple[int, int | bytes]]:
    """The fields of a message with their numbers. Kinds 1 and 5 are left out."""
    fields, place = [], 0
    while place < len(data):
        key, place = _read(data, place)
        field, kind = key >> 3, key & 7
        if kind == 0:
            value, place = _read(data, place)
            fields.append((field, value))
            continue
        if kind == 2:
            length, place = _read(data, place)
        elif kind in (1, 5):
            length = 8 if kind == 1 else 4
        else:
            raise ValueError(f"unknown kind {kind}")
        if place + length > len(data):
            raise ValueError("the data ends in the middle of a field")
        if kind == 2:
            fields.append((field, data[place : place + length]))
        place += length
    return fields


def _read(data, place):
    """The varint at this place, and the place behind it."""
    n = 0
    for i, byte in enumerate(data[place : place + 10]):
        n |= (byte & 127) << 7 * i
        if byte < 128:
            return n, place + i + 1
    raise ValueError("a number without an end")

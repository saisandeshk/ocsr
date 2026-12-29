# Bytes, the smallest number that needs them, and what the first byte begins with.
SHAPES = [(1, 0, 0x00), (2, 0x80, 0xC0), (3, 0x800, 0xE0), (4, 0x10000, 0xF0)]


def to_bytes(code: int) -> bytes:
    """The one to four bytes of UTF-8 that write this code point."""
    if not 0 <= code <= 0x10FFFF or 0xD800 <= code <= 0xDFFF:
        raise ValueError(f"{code} is not the number of a letter")
    n, _, head = max(shape for shape in SHAPES if code >= shape[1])
    rest = [0x80 | code >> 6 * i & 0x3F for i in reversed(range(n - 1))]
    return bytes([head | code >> 6 * (n - 1), *rest])


def to_codes(data: bytes) -> list[int]:
    """The code points that these bytes hold. A ValueError if they are not UTF-8."""
    codes, at = [], 0
    while at < len(data):
        first = data[at]
        ones = 8 - (first ^ 0xFF).bit_length()
        if ones == 1 or ones > 4:
            raise ValueError(f"no letter begins with the byte {first:02x}")
        n = max(ones, 1)
        code = first & 0x7F >> ones
        for byte in data[at + 1 : at + n]:
            code = code << 6 | byte & 0x3F
        # Written in the only right way, the number gives the same bytes again.
        if to_bytes(code) != data[at : at + n]:
            raise ValueError(f"wrong bytes at {at}")
        codes.append(code)
        at += n
    return codes

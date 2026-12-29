import struct
from typing import NamedTuple

LOAD, STACK, RELRO = 1, 0x6474E551, 0x6474E552
EXECUTE, WRITE = 1, 2


def check(condition: bool, what: str) -> None:
    """Refuses the file if something about it is not true."""
    if not condition:
        raise ValueError(what)


def segments(data: bytes) -> "list[Segment]":
    """The table of segments of an ELF file with 64 bits. Raises a ValueError
    if something in it does not lie inside the file."""
    check(len(data) >= 64, "too short for a header")
    check(data[:6] == b"\x7fELF\x02\x01", "no ELF file with 64 bits, little-endian")
    (table,) = struct.unpack_from("<Q", data, 32)
    size, count = struct.unpack_from("<HH", data, 54)
    check(count == 0 or size == 56, "entries of an unknown size")
    check(count == 0 or table + 56 * count <= len(data), "the table is cut off")

    found = []
    for i in range(count):
        # Between them are two addresses, of 8 bytes each.
        entry = Segment(*struct.unpack_from("<IIQ16xQQ", data, table + 56 * i))
        check(entry.offset + entry.in_file <= len(data), f"segment {i} is cut off")
        fits = entry.type != LOAD or entry.in_file <= entry.in_memory
        check(fits, f"segment {i} does not fit into its memory")
        found.append(entry)
    return found


def protections(data: bytes) -> dict[str, bool]:
    """ "any_address", "stack_not_executable", "no_writable_code" and
    "read_only_after_start" of an ELF file."""
    table = segments(data)
    stack = [s.flags for s in table if s.type == STACK]
    loaded = [s.flags for s in table if s.type == LOAD]
    return {
        "any_address": struct.unpack_from("<H", data, 16) == (3,),
        "stack_not_executable": bool(stack) and not any(f & EXECUTE for f in stack),
        "no_writable_code": not any(f & EXECUTE and f & WRITE for f in loaded),
        "read_only_after_start": any(s.type == RELRO for s in table),
    }


# Ready to use:


class Segment(NamedTuple):
    """One entry of the table: what it is, what may be done with it,
    where it begins in the file, and its size there and in memory."""

    type: int
    flags: int
    offset: int
    in_file: int
    in_memory: int


def make(kind: int, entries: list[tuple[int, int, bytes]]) -> bytes:
    """A small ELF file with a (type, flags, content) for each segment."""
    at = 64 + 56 * len(entries)
    head = b"\x7fELF\x02\x01\x01" + bytes(9)
    head += struct.pack(
        "<HHIQQQIHHHHHH", kind, 62, 1, 0, 64, 0, 0, 64, 56, len(entries), 0, 0, 0
    )
    table = body = b""
    for type, flags, content in entries:
        size, place = len(content), at + len(body)
        table += struct.pack(
            "<IIQQQQQQ", type, flags, place, place, place, size, size, 1
        )
        body += content
    return head + table + body

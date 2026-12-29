import struct
from typing import NamedTuple


def segments(data: bytes) -> "list[Segment]":
    """The table of segments of an ELF file with 64 bits. Raises a ValueError
    if something in it does not lie inside the file."""
    ...


def protections(data: bytes) -> dict[str, bool]:
    """ "any_address", "stack_not_executable", "no_writable_code" and
    "read_only_after_start" of an ELF file."""
    ...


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

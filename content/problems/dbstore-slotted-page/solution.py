import struct


class Page:
    """Rows of different lengths in a block of bytes, each found by its slot."""

    def __init__(self, data: bytearray):
        """The page that these bytes are. All zeros are an empty page."""
        self.data = data

    def insert(self, row: bytes) -> int | None:
        """Stores a row and returns its slot, or None if the page has no room."""
        rows = self._rows()
        slot = rows.index(None) if None in rows else len(rows)
        rows[slot : slot + 1] = [row]
        return slot if self._write(rows) else None

    def read(self, slot: int) -> bytes | None:
        """The row in this slot, or None if it was deleted."""
        at, length = struct.unpack_from(">HH", self.data, 2 + 4 * slot)
        return bytes(self.data[at : at + length]) if length else None

    def delete(self, slot: int) -> None:
        """Frees the slot and the bytes of its row."""
        rows = self._rows()
        rows[slot] = None
        self._write(rows)

    def update(self, slot: int, row: bytes) -> bool:
        """Puts another row into the slot. False if there is no room for it."""
        rows = self._rows()
        rows[slot] = row
        return self._write(rows)

    def _rows(self) -> list[bytes | None]:
        (count,) = struct.unpack_from(">H", self.data, 0)
        return [self.read(slot) for slot in range(count)]

    def _write(self, rows: list[bytes | None]) -> bool:
        """Writes the whole page anew, with the rows pushed against its end."""
        end = len(self.data)
        if 2 + 4 * len(rows) + sum(len(row) for row in rows if row) > end:
            return False
        struct.pack_into(">H", self.data, 0, len(rows))
        for slot, row in enumerate(rows):
            if row:
                self.data[end - len(row) : end] = row
                end -= len(row)
            place = (end, len(row)) if row else (0, 0)
            struct.pack_into(">HH", self.data, 2 + 4 * slot, *place)
        return True

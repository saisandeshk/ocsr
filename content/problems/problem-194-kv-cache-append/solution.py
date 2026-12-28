import numpy as np


class GrowingCache:
    """Rows of d numbers, in memory that doubles when it is full."""

    def __init__(self, d: int, room: int = 4):
        """An empty cache with room for so many rows."""
        self.memory = np.empty((room, d))
        self.length = self.copied = 0

    @property
    def room(self) -> int:
        return len(self.memory)

    def __len__(self) -> int:
        """The number of rows in the cache."""
        return self.length

    def append(self, rows: np.ndarray) -> np.ndarray:
        """Adds rows (n, d) and returns a view of all rows so far."""
        end = self.length + len(rows)
        room = self.room
        while room < end:
            room *= 2
        if room > self.room:
            larger = np.empty((room, self.memory.shape[1]))
            larger[: self.length] = self.memory[: self.length]
            self.memory = larger
            self.copied += self.length
        self.memory[self.length : end] = rows
        self.length = end
        return self.memory[:end]

    def cut(self, length: int) -> None:
        """Keeps the first `length` rows only."""
        if not 0 <= length <= self.length:
            raise ValueError(f"cannot keep {length} of {self.length} rows")
        self.length = length

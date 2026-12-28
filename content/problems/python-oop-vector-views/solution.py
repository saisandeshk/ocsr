from typing import Any


class Vector:
    """A look at every stride-th element of a list, from offset on.

    It copies nothing.
    """

    def __init__(
        self, buffer: list, offset: int = 0, stride: int = 1, length: int | None = None
    ):
        self.buffer, self.offset, self.stride = buffer, offset, stride
        self.length = len(buffer) if length is None else length

    def __len__(self) -> int:
        return self.length

    def _place(self, i: int) -> int:
        """Where element i stands in the buffer."""
        if not -self.length <= i < self.length:
            raise IndexError(
                f"there is no element {i} in a vector of length {self.length}"
            )
        return self.offset + (i % self.length) * self.stride

    def __getitem__(self, key: int | slice) -> Any:
        """An element, or for a slice another Vector on the same buffer."""
        if not isinstance(key, slice):
            return self.buffer[self._place(key)]
        start, stop, step = key.indices(self.length)
        length = len(range(start, stop, step))
        return Vector(
            self.buffer, self.offset + start * self.stride, step * self.stride, length
        )

    def __setitem__(self, key: int, value: Any) -> None:
        self.buffer[self._place(key)] = value

    def tolist(self) -> list:
        return [self[i] for i in range(self.length)]

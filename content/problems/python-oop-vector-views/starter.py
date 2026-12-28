from typing import Any


class Vector:
    """A look at every stride-th element of a list, from offset on.

    It copies nothing.
    """

    def __init__(
        self, buffer: list, offset: int = 0, stride: int = 1, length: int | None = None
    ):
        ...

    def __len__(self) -> int:
        ...

    def __getitem__(self, key: int | slice) -> Any:
        """An element, or for a slice another Vector on the same buffer."""
        ...

    def __setitem__(self, key: int, value: Any) -> None:
        ...

    def tolist(self) -> list:
        ...

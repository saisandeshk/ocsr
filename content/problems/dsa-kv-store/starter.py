from collections.abc import Callable


class Store:
    """Values under a key, some of which end by themselves."""

    def __init__(self, clock: Callable[[], float]):
        """clock() returns the time in seconds."""
        ...

    def set(self, key: str, value: object, seconds: float | None = None) -> None:
        """Stores a value, for so many seconds or forever."""
        ...

    def get(self, key: str, default: object = None) -> object:
        """The value, or `default` if there is none (any more)."""
        ...

    def __len__(self) -> int:
        """How many values are alive."""
        ...

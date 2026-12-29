from collections.abc import Callable, Hashable


class Cache:
    """A cache for several programs, which share each set or have parts of it."""

    def __init__(
        self, sets: int, ways: int, width: int, parts: dict[str, int] | None = None
    ):
        """An empty cache: so many sets of so many lines of so many bytes."""
        ...

    def room(self, who: str) -> int:
        """How many lines this program can have in one set."""
        ...

    def access(self, who: str, address: int) -> bool:
        """Whether the line of this address was there. Now it is."""
        ...


def watch(cache: Cache, run: Callable[[], None]) -> tuple[int, ...]:
    """The sets in which "eve" misses some of her lines after `run()`."""
    ...


def leaked_bits(observations: list[Hashable]) -> float:
    """How many bits an observation says about a secret, from what was observed
    for each of its equally likely values."""
    ...

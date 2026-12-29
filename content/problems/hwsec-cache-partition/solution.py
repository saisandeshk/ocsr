from collections import Counter, defaultdict
from collections.abc import Callable, Hashable
from math import log2


class Cache:
    """A cache for several programs, which share each set or have parts of it."""

    def __init__(
        self, sets: int, ways: int, width: int, parts: dict[str, int] | None = None
    ):
        """An empty cache: so many sets of so many lines of so many bytes."""
        self.sets, self.ways, self.width, self.parts = sets, ways, width, parts
        self.lines = defaultdict(dict)  # the lines that compete, the oldest first

    def room(self, who: str) -> int:
        """How many lines this program can have in one set."""
        return self.parts[who] if self.parts else self.ways

    def access(self, who: str, address: int) -> bool:
        """Whether the line of this address was there. Now it is."""
        line = address // self.width
        rivals = self.lines[line % self.sets, who if self.parts else None]
        there = rivals.pop((who, line), False)
        if len(rivals) == self.room(who):
            del rivals[next(iter(rivals))]
        rivals[who, line] = True
        return there


def watch(cache: Cache, run: Callable[[], None]) -> tuple[int, ...]:
    """The sets in which "eve" misses some of her lines after `run()`."""
    lines = range(cache.room("eve") * cache.sets)
    for line in lines:
        cache.access("eve", line * cache.width)
    run()
    gone = [n for n in lines if not cache.access("eve", n * cache.width)]
    return tuple(sorted({n % cache.sets for n in gone}))


def leaked_bits(observations: list[Hashable]) -> float:
    """How many bits an observation says about a secret, from what was observed
    for each of its equally likely values."""
    n = len(observations)
    return sum(c / n * log2(n / c) for c in Counter(observations).values())

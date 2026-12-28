import heapq
from collections.abc import Callable


class Store:
    """Values under a key, some of which end by themselves."""

    def __init__(self, clock: Callable[[], float]):
        """clock() returns the time in seconds."""
        self.clock = clock
        self.values: dict[
            str, tuple[object, float | None]
        ] = {}  # the value and its end
        self.ends: list[
            tuple[float, str]
        ] = []  # a heap, in which some entries are out of date

    def set(self, key: str, value: object, seconds: float | None = None) -> None:
        """Stores a value, for so many seconds or forever."""
        self.forget()
        end = None if seconds is None else self.clock() + seconds
        self.values[key] = value, end
        if end is not None:
            heapq.heappush(self.ends, (end, key))

    def get(self, key: str, default: object = None) -> object:
        """The value, or `default` if there is none (any more)."""
        self.forget()
        return self.values[key][0] if key in self.values else default

    def __len__(self) -> int:
        """How many values are alive."""
        self.forget()
        return len(self.values)

    def forget(self) -> None:
        """Lets go of everything that has expired."""
        now = self.clock()
        while self.ends and self.ends[0][0] <= now:
            end, key = heapq.heappop(self.ends)
            if key in self.values and self.values[key][1] == end:
                del self.values[key]

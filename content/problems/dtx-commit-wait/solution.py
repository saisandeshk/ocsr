class Store:
    """One machine that keeps every version of its values, with the time of each."""

    def __init__(self, clock: "Clock"):
        """An empty machine with this clock."""
        self.clock = clock
        self.versions: dict[str, list[tuple[int, object]]] = {}

    def write(self, key: str, value: object) -> int:
        """Stores a new version, and returns its time when that is surely past."""
        time = self.clock.now()[1]
        self._wait_until_past(time)
        self.versions.setdefault(key, []).append((time, value))
        return time

    def read(self, key: str, time: int) -> object:
        """The value that the key had at this time, or None. It never changes later."""
        self._wait_until_past(time)
        for since, value in reversed(self.versions.get(key, [])):
            if since <= time:
                return value
        return None

    def _wait_until_past(self, time: int) -> None:
        while self.clock.now()[0] <= time:
            self.clock.sleep()


# Ready to use:


class World:
    """The true time, which no machine can see."""

    def __init__(self):
        self.time = 1000


class Clock:
    """A clock that goes wrong by a fixed amount, and knows how large that can be."""

    def __init__(self, world: World, wrong: int, error: int):
        """wrong: how far it is ahead, from -error to error."""
        self.world, self.wrong, self.error = world, wrong, error

    def now(self) -> tuple[int, int]:
        """The earliest and the latest time that it can be. The true one is between."""
        shown = self.world.time + self.wrong
        return shown - self.error, shown + self.error

    def sleep(self) -> None:
        """Lets one tick of the true time pass."""
        self.world.time += 1

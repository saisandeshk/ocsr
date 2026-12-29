class Store:
    """One machine that keeps every version of its values, with the time of each."""

    def __init__(self, clock: "Clock"):
        """An empty machine with this clock."""
        ...

    def write(self, key: str, value: object) -> int:
        """Stores a new version, and returns its time when that is surely past."""
        ...

    def read(self, key: str, time: int) -> object:
        """The value that the key had at this time, or None. It never changes later."""
        ...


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

from bisect import bisect_left


def merge(new: list[tuple], old: list[tuple], last: bool) -> list[tuple]:
    """One sorted run of two. The entries of `new` count, and with `last` those that
    say "deleted" are left out."""
    merged, i, j = [], 0, 0
    while i < len(new) or j < len(old):
        if j == len(old) or (i < len(new) and new[i][0] <= old[j][0]):
            if j < len(old) and new[i][0] == old[j][0]:
                j += 1
            entry = new[i]
            i += 1
        else:
            entry = old[j]
            j += 1
        if entry[1] is not None or not last:
            merged.append(entry)
    return merged


class Tree:
    """Changes in memory, and below them sorted runs that become larger."""

    def __init__(self, limit: int, grow: int):
        """An empty tree. The memory holds `limit` keys, and each level `grow` times as
        many as the one above."""
        self.limit, self.grow = limit, grow
        self.memory: dict = {}
        self.levels: list[list[tuple]] = []
        self.written = 0

    def put(self, key, value) -> None:
        """Gives the key a value."""
        self.memory[key] = value
        if len(self.memory) == self.limit:
            run, self.memory = sorted(self.memory.items()), {}
            self._sink(run)

    def delete(self, key) -> None:
        """Removes the key."""
        self.put(key, None)

    def get(self, key):
        """The newest value of the key, or None."""
        if key in self.memory:
            return self.memory[key]
        for run in self.levels:
            at = bisect_left(run, key, key=lambda entry: entry[0])
            if at < len(run) and run[at][0] == key:
                return run[at][1]
        return None

    def _sink(self, run):
        """Merges the run into level 0, and what is too much there into the next."""
        i = 0
        while run:
            if i == len(self.levels):
                self.levels.append([])
            run = merge(run, self.levels[i], last=not any(self.levels[i + 1 :]))
            self.written += len(run)
            if len(run) <= self.limit * self.grow ** (i + 1):
                self.levels[i] = run
                return
            self.levels[i] = []
            i += 1

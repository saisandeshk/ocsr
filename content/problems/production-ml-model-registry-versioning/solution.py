class Registry:
    """Every version of a model, and which one is live."""

    def __init__(self):
        self.versions: dict[int, tuple[str, float]] = {}
        self._row: list[int] = []

    def add(self, path: str, score: float) -> int:
        """Enters a new version, and returns its number: 1, 2, 3, and so on."""
        number = len(self.versions) + 1
        self.versions[number] = (path, score)
        return number

    @property
    def live(self) -> int | None:
        """The number of the live version, or None."""
        return self._row[-1] if self._row else None

    def promote(self, version: int) -> None:
        """Makes this version live. KeyError if there is no such version."""
        if version not in self.versions:
            raise KeyError(version)
        if version != self.live:
            self._row.append(version)

    def rollback(self) -> int:
        """Makes the version live that was live before, and returns its number.

        RuntimeError if there is none.
        """
        if len(self._row) < 2:
            raise RuntimeError("no version was live before this one")
        self._row.pop()
        return self._row[-1]

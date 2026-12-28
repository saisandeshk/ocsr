class Registry:
    """Every version of a model, and which one is live."""

    def __init__(self):
        self.versions: dict[int, tuple[str, float]] = {}
        ...

    def add(self, path: str, score: float) -> int:
        """Enters a new version, and returns its number: 1, 2, 3, and so on."""
        ...

    @property
    def live(self) -> int | None:
        """The number of the live version, or None."""
        ...

    def promote(self, version: int) -> None:
        """Makes this version live. KeyError if there is no such version."""
        ...

    def rollback(self) -> int:
        """Makes the version live that was live before, and returns its number.

        RuntimeError if there is none.
        """
        ...

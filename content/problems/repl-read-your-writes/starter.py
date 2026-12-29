class Session:
    """The reads and writes of one user, who never sees time run backward."""

    def __init__(
        self, leader: "Leader", followers: list["Follower"], token: int = 0
    ):
        ...

    def write(self, key: str, value: object) -> None:
        """Writes through the leader."""
        ...

    def read(self, key: str) -> object:
        """The value from the next follower that is far enough, or from the leader."""
        ...


# Ready to use:


class Leader:
    """The copy to which all changes go. They have the numbers 1, 2, 3 and so on."""

    def __init__(self):
        self.changes: list[tuple[str, object]] = []

    @property
    def position(self) -> int:
        return len(self.changes)

    def write(self, key: str, value: object) -> int:
        self.changes.append((key, value))
        return self.position

    def read(self, key: str) -> object:
        return dict(self.changes[: self.position]).get(key)


class Follower(Leader):
    """A copy that is behind, until it catches up."""

    def __init__(self, leader: Leader):
        self.changes, self._position = leader.changes, 0

    @property
    def position(self) -> int:
        return self._position

    def catch_up(self) -> None:
        self._position = len(self.changes)

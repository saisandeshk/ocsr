from dataclasses import dataclass, field


def append(follower: "Follower", message: "Append") -> "Reply":
    """Brings the log of the follower in line with the message of the leader."""
    ...


# Ready to use:


@dataclass(frozen=True)
class Entry:
    """A command, and the term in which a leader put it into its log."""

    term: int
    command: str


@dataclass
class Follower:
    """What a follower knows."""

    term: int = 0
    log: list[Entry] = field(default_factory=list)
    commit: int = 0


@dataclass(frozen=True)
class Append:
    """A message of the leader: these entries come after the entry `before`."""

    term: int
    before: int
    before_term: int
    entries: list[Entry]
    commit: int


@dataclass(frozen=True)
class Reply:
    """The term of the follower, whether it agreed, and a number for the leader."""

    term: int
    ok: bool
    index: int

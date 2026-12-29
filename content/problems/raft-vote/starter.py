from dataclasses import dataclass, field


def stand(server: "Server") -> "Request":
    """Starts an election and returns the request to all others."""
    ...


def vote(server: "Server", request: "Request") -> "Reply":
    """The answer of a server that is asked for its vote."""
    ...


def count(server: "Server", voter: str, reply: "Reply") -> None:
    """Takes note of a reply to the request of this server."""
    ...


# Ready to use:


@dataclass
class Server:
    """What a server knows. The log has the term of each entry."""

    name: str
    size: int
    log: list[int] = field(default_factory=list)
    term: int = 0
    voted_for: str | None = None
    role: str = "follower"
    votes: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class Request:
    """The question of a candidate for a vote."""

    term: int
    name: str
    last_term: int
    length: int


@dataclass(frozen=True)
class Reply:
    """The term of the voter, and whether the vote was given."""

    term: int
    granted: bool

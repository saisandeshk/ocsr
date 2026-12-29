from dataclasses import dataclass, field


def stand(server: "Server") -> "Request":
    """Starts an election and returns the request to all others."""
    server.term += 1
    server.role, server.voted_for, server.votes = "candidate", server.name, set()
    _add_vote(server, server.name)
    return Request(server.term, server.name, *_last(server))


def vote(server: "Server", request: "Request") -> "Reply":
    """The answer of a server that is asked for its vote."""
    _notice(server, request.term)
    granted = (
        request.term == server.term
        and server.voted_for in (None, request.name)
        and (request.last_term, request.length) >= _last(server)
    )
    if granted:
        server.voted_for = request.name
    return Reply(server.term, granted)


def count(server: "Server", voter: str, reply: "Reply") -> None:
    """Takes note of a reply to the request of this server."""
    _notice(server, reply.term)
    if server.role == "candidate" and reply.granted and reply.term == server.term:
        _add_vote(server, voter)


def _last(server):
    """The term of the last entry and the length of the log."""
    return (server.log[-1] if server.log else 0), len(server.log)


def _notice(server, term):
    """Takes over a larger term."""
    if term > server.term:
        server.term, server.voted_for = term, None
        server.role, server.votes = "follower", set()


def _add_vote(server, voter):
    server.votes.add(voter)
    if 2 * len(server.votes) > server.size:
        server.role = "leader"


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

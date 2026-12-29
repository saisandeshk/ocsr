from typing import NamedTuple


class BadRequest(Exception):
    def __init__(self, status: int) -> None:
        super().__init__(status)
        self.status = status


class Request(NamedTuple):
    method: str
    target: str
    headers: dict[str, str]
    body: bytes


def parse_head(head: bytes) -> tuple[str, str, dict[str, str]]:
    """
    head: the first line and the header lines, without the empty line at the end
    returns: the method, the target, and the headers with their names in lowercase
    """
    ...


class Parser:
    """Turns pieces of a stream into requests."""

    def __init__(self, max_head: int = 8192, max_body: int = 1_000_000) -> None:
        ...

    def feed(self, data: bytes) -> None:
        ...

    def next(self) -> Request | None:
        """returns: the next complete request, or None if more bytes are needed"""
        ...

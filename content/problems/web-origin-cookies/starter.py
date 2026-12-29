from typing import NamedTuple


def origin(url: str) -> tuple[str, str, int]:
    """(scheme, host, port) of an address with http or https."""
    ...


def cookies_for(cookies: "list[Cookie]", url: str) -> list[str]:
    """The names of the cookies that go along with a request to this address,
    those with the longest paths first."""
    ...


# Ready to use:


class Cookie(NamedTuple):
    """A cookie, the host that set it, and where it may go."""

    name: str
    host: str
    domain: str | None = None
    path: str = "/"
    secure: bool = False

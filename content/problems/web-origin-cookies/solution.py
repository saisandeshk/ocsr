import re
from typing import NamedTuple
from urllib.parse import urlsplit

PORTS = {"http": 80, "https": 443}


def origin(url: str) -> tuple[str, str, int]:
    """(scheme, host, port) of an address with http or https."""
    parts = urlsplit(url)
    if parts.scheme not in PORTS or not parts.hostname:
        raise ValueError(f"no address of a web page: {url}")
    port = PORTS[parts.scheme] if parts.port is None else parts.port
    return parts.scheme, parts.hostname, port


def host_fits(cookie: "Cookie", host: str) -> bool:
    """Whether the cookie may go to this host."""
    if cookie.domain is None:
        return host == cookie.host.lower()
    domain = cookie.domain.lower().removeprefix(".")
    is_number = re.fullmatch(r"[\d.]+", host) or ":" in host
    return host == domain or (not is_number and host.endswith("." + domain))


def path_fits(cookie: "Cookie", path: str) -> bool:
    """Whether the path is that of the cookie, or lies below it."""
    return path == cookie.path or path.startswith(cookie.path.rstrip("/") + "/")


def cookies_for(cookies: "list[Cookie]", url: str) -> list[str]:
    """The names of the cookies that go along with a request to this address,
    those with the longest paths first."""
    scheme, host, _ = origin(url)
    path = urlsplit(url).path or "/"
    fitting = [
        c
        for c in cookies
        if host_fits(c, host)
        and path_fits(c, path)
        and (scheme == "https" or not c.secure)
    ]
    return [c.name for c in sorted(fitting, key=lambda c: -len(c.path))]


# Ready to use:


class Cookie(NamedTuple):
    """A cookie, the host that set it, and where it may go."""

    name: str
    host: str
    domain: str | None = None
    path: str = "/"
    secure: bool = False

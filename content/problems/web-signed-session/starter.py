import base64
import hashlib
import hmac
import json


def issue(data: dict, keys: list[bytes], now: int, lifetime: int) -> str:
    """A ticket with this data for so many seconds, "body.signature",
    signed with the first key."""
    ...


def read(ticket: str, keys: list[bytes], now: int) -> dict | None:
    """The data of a ticket that one of the keys has signed and whose time
    is not over, or None."""
    ...


# Ready to use:


def b64(raw: bytes) -> str:
    """Bytes as letters, digits, "-" and "_"."""
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def unb64(text: str) -> bytes:
    """The bytes behind such a text."""
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

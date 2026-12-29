import base64
import hashlib
import hmac
import json


def sign(body: str, key: bytes) -> str:
    """The signature of a body, as text."""
    return b64(hmac.new(key, body.encode(), hashlib.sha256).digest())


def issue(data: dict, keys: list[bytes], now: int, lifetime: int) -> str:
    """A ticket with this data for so many seconds, "body.signature",
    signed with the first key."""
    body = b64(json.dumps({"data": data, "until": now + lifetime}).encode())
    return f"{body}.{sign(body, keys[0])}"


def read(ticket: str, keys: list[bytes], now: int) -> dict | None:
    """The data of a ticket that one of the keys has signed and whose time
    is not over, or None."""
    body, _, signature = ticket.partition(".")
    given = signature.encode()
    if not any(hmac.compare_digest(sign(body, k).encode(), given) for k in keys):
        return None
    content = json.loads(unb64(body))
    return content["data"] if now < content["until"] else None


# Ready to use:


def b64(raw: bytes) -> str:
    """Bytes as letters, digits, "-" and "_"."""
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def unb64(text: str) -> bytes:
    """The bytes behind such a text."""
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

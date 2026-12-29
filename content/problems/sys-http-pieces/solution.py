import re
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
    first, *lines = head.decode("latin-1").split("\r\n")
    parts = first.split(" ")
    if len(parts) != 3 or not all(parts) or re.search(r"[\r\n]", first):
        raise BadRequest(400)
    method, target, version = parts
    if version not in ("HTTP/1.0", "HTTP/1.1"):
        raise BadRequest(505)
    headers: dict[str, str] = {}
    for line in lines:
        if not (match := re.fullmatch(r"([^ \t\r\n:]+):([^\r\n]*)", line)):
            raise BadRequest(400)
        name, value = match[1].lower(), match[2].strip(" \t")
        headers[name] = f"{headers[name]}, {value}" if name in headers else value
    return method, target, headers


class Parser:
    def __init__(self, max_head: int = 8192, max_body: int = 1_000_000) -> None:
        self.max_head, self.max_body = max_head, max_body
        self.buffer = bytearray()
        self.head: tuple[str, str, dict[str, str]] | None = None
        self.length = 0
        self.failed: int | None = None

    def feed(self, data: bytes) -> None:
        self.buffer += data

    def next(self) -> Request | None:
        if self.failed is not None:
            raise BadRequest(self.failed)
        try:
            if self.head is None and not self._read_head():
                return None
        except BadRequest as error:
            self.failed = error.status
            raise
        if len(self.buffer) < self.length:
            return None
        request = Request(*self.head, self._take(self.length))
        self.head = None
        return request

    def _read_head(self) -> bool:
        end = self.buffer.find(b"\r\n\r\n", 0, self.max_head)
        if end < 0:
            if len(self.buffer) >= self.max_head:
                raise BadRequest(431)
            return False
        head = parse_head(self._take(end + 4)[:-4])
        length = head[2].get("content-length", "0")
        if "transfer-encoding" in head[2]:
            raise BadRequest(501)
        if not re.fullmatch("[0-9]+", length):
            raise BadRequest(400)
        if int(length) > self.max_body:
            raise BadRequest(413)
        self.head, self.length = head, int(length)
        return True

    def _take(self, n: int) -> bytes:
        data = bytes(self.buffer[:n])
        del self.buffer[:n]
        return data

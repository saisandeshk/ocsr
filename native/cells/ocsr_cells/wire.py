# What goes to the desk and what comes from it.
#
# Text goes to 1 and 2 as in any program, from Python, from C and from programs that a cell starts. Everything else is
# JSON, one message to a line: file 4 leads to the desk, file 3 comes from it.
import contextlib
import io
import json
import os
import select
import struct
import termios
import threading
import time
from fcntl import ioctl

IN, OUT = 3, 4


class Wire:
    def __init__(self):
        for fd in (IN, OUT):
            os.set_inheritable(fd, False)
        self.main = threading.get_ident()
        self.lock = threading.RLock()
        self.forked = False  # in a child that is a copy: it may print, but not speak for the session
        self.inside = False  # the main thread is in the middle of a message: an interrupt waits for its end
        self.interrupted = False
        self.later = []
        self.noisy = 0.0
        self.rest = b""
        self.inbox = []

    def fork(self):
        self.forked = True
        self.inside = False
        self.lock = threading.RLock()

    def settle(self):
        """The desk hears three voices, and only what it has read is sure to stand before what is said next."""
        now = time.monotonic()
        if now < self.noisy or self.forked:
            return
        nap = 0.0001
        until, first = now + 5, None  # a desk that does not read is only busy, and comes
        while any(left := [waiting(fd) for fd in (1, 2, OUT)]):
            t = time.monotonic()
            if first is None:
                first = left
            elif left != first:
                until, first = min(until, t + 0.5), left
            if t > until:
                # It reads, and there is always more: something in the background never stops. Order is not worth waiting for.
                self.noisy = t + 5
                return
            time.sleep(nap)
            nap = min(0.002, nap * 1.5)

    def send(self, fd, data):
        if threading.get_ident() != self.main:
            self.put(fd, data)
        elif self.inside:  # something that prints while it is thrown away, in the middle of a message
            self.later.append((fd, data))
        else:
            with self.whole():
                self.put(fd, data)
                while self.later:
                    self.put(*self.later.pop(0))

    def put(self, fd, data):
        if self.forked and fd == OUT:
            return
        with self.lock:
            if fd != 1:
                self.settle()
            self.write(fd, data)
            if fd != 1:
                self.settle()

    def write(self, fd, data):
        view = memoryview(data)
        try:
            while view:
                view = view[os.write(fd, view) :]
        except OSError:
            pass  # the desk is gone, and this process soon

    @contextlib.contextmanager
    def whole(self):
        """An interrupt that comes inside waits until the end."""
        self.inside = True
        try:
            yield
        finally:
            self.inside = False
        if self.interrupted:
            self.interrupted = False
            raise KeyboardInterrupt

    def say(self, **message):
        self.send(OUT, json.dumps(message, separators=(",", ":"), default=str).encode("utf-8", "replace") + b"\n")

    def reply(self, ask, text):
        """An answer that has no place among what is printed: it goes at once. `text` is JSON already."""
        with self.whole(), self.lock:
            self.write(OUT, f'{{"t":"know","ask":{ask},"r":{text}}}\n'.encode())

    def read(self):
        """Reads what has come, waiting when there is nothing. Returns False when the desk is gone."""
        select.select([IN], [], [])
        with self.whole():
            got = os.read(IN, 1 << 16)
            *lines, self.rest = (self.rest + got).split(b"\n")
            self.inbox += [json.loads(line) for line in lines if line]
        return bool(got)

    def answer(self):
        """Waits for the desk to answer. Whatever else comes meanwhile keeps its turn."""
        while True:
            for i, m in enumerate(self.inbox):
                if m.get("do") == "answer":
                    del self.inbox[i]
                    return m
            if not self.read():
                raise EOFError("The desk is gone.")

    def forget_answers(self):
        self.inbox = [m for m in self.inbox if m.get("do") != "answer"]


def waiting(fd):
    """How many bytes that were written there have not been read yet."""
    try:
        return struct.unpack("i", ioctl(fd, termios.TIOCOUTQ, b"\0\0\0\0"))[0]
    except OSError:  # it leads elsewhere now
        return 0


class Bytes(io.RawIOBase):
    """sys.stdout.buffer"""

    def __init__(self, stream):
        self.stream = stream

    def writable(self):
        return True

    def write(self, data):
        self.stream.flush()
        data = bytes(data)
        self.stream.wire.send(self.stream.fd, data)
        return len(data)


class Stream(io.TextIOBase):
    """sys.stdout and sys.stderr. A line goes out when it is whole, and what stands without an end when a moment has passed."""

    encoding = "utf-8"
    errors = "replace"
    mode = "w"

    def __init__(self, wire, fd):
        self.wire = wire
        self.fd = fd
        self.other = self
        self.parts = []
        self.last = 0.0
        self.buffer = Bytes(self)
        self.name = {1: "<stdout>", 2: "<stderr>"}[fd]

    def writable(self):
        return True

    def isatty(self):
        return False

    def fileno(self):
        return self.fd

    def write(self, text):
        if not isinstance(text, str):
            raise TypeError(f"write() argument must be str, not {type(text).__name__}")
        if text:
            if self.other.parts:  # what was printed before stands before
                self.other.flush()
            self.parts.append(text)
            if "\n" in text or "\r" in text or time.monotonic() - self.last > 0.05:
                self.flush()
        return len(text)

    def flush(self):
        if self.parts:
            parts, self.parts = self.parts, []
            self.last = time.monotonic()
            self.wire.send(self.fd, "".join(parts).encode("utf-8", "replace"))

    def close(self):
        self.flush()

    def reconfigure(self, **_):
        pass


class Asked(io.TextIOBase):
    """sys.stdin: whoever reads a line asks for it."""

    encoding = "utf-8"

    def __init__(self, ask):
        self.ask = ask

    def readable(self):
        return True

    def isatty(self):
        return False

    def readline(self, size=-1):
        return self.ask("") + "\n"

    def read(self, size=-1):
        return self.readline()

    def __iter__(self):
        return self

    def __next__(self):
        return self.readline()

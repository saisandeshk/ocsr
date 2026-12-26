"""What the tests about networks share: the reader's program as a server, and connections that say in a sentence what
went wrong. It lies beside every tests.py while that runs."""

import ctypes
import json
import os
import pathlib
import select
import signal
import socket
import struct
import subprocess
import threading
import time
import zlib

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])
HERE = pathlib.Path(__file__).parent
patience = 3.0  # seconds. After one wait in vain the others are shorter: it is often the same mistake.


def fail(why):
    pytest.fail(why, pytrace=False)


def give_up(why):
    global patience
    patience = 0.7
    fail(why() if callable(why) else why)


def until(what, why):
    """Waits until what() is true, and returns what it said. If that does not happen, the test fails with this sentence, or
    with the one that why() makes then."""
    end = time.monotonic() + patience
    while not (said := what()):
        if time.monotonic() > end:
            give_up(why)
        time.sleep(0.003)
    return said


def free_port(kind=socket.SOCK_STREAM):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def is_open(port, kind="tcp"):
    """Whether a program waits on this port. Seen in the tables of the kernel, so that no connection is used up."""
    for table in (kind, kind + "6"):
        try:
            rows = pathlib.Path(f"/proc/net/{table}").read_text().splitlines()[1:]
        except FileNotFoundError:
            continue
        for row in rows:
            _, local, _, state, *_ = row.split()
            if int(local.rpartition(":")[2], 16) == port and state == ("0A" if kind == "tcp" else "07"):
                return True
    return False


def end_with_us():
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG


class Program:
    """The reader's program, running. It ends with the `with` statement it is used in."""

    def __init__(self, *args, env=None, **more):
        self.args = [str(a) for a in args]
        self.p = subprocess.Popen([*PROGRAM, *self.args], env={**os.environ, **(env or {})}, preexec_fn=end_with_us, process_group=0, **more)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            os.killpg(self.p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.p.wait()
        for f in (self.p.stdin, self.p.stdout, self.p.stderr):
            if f:
                f.close()

    @property
    def pid(self):
        return self.p.pid

    def opens(self, port, kind="tcp"):
        """Waits until the program can be reached on this port."""

        def ready():
            if self.p.poll() is not None:
                fail(f"Your program ended with status {self.p.returncode} instead of waiting on port {port}.")
            return is_open(port, kind)

        until(ready, f"Nothing waits on port {port}.")
        return self

    def status(self, within=0):
        """Waits for the end of the program and returns its status. `within`: how many seconds a correct one may need."""
        try:
            return self.p.wait(max(patience, within))
        except subprocess.TimeoutExpired:
            give_up("Your program did not come to an end.")

    def is_running(self):
        return self.p.poll() is None

    def memory(self):
        """The megabytes that the program uses."""
        with open(f"/proc/{self.pid}/statm") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e6

    def busy(self, seconds):
        """The share of this time in which the program kept a processor busy, or stood in line for one."""

        def used():
            with open(f"/proc/{self.pid}/schedstat") as f:
                return sum(map(int, f.read().split()[:2])) / 1e9

        before = used()
        time.sleep(seconds)
        return (used() - before) / seconds

    def signal(self, number):
        self.p.send_signal(number)

    def pauses(self):
        """Whether the program sleeps, and how often it has begun to."""
        with open(f"/proc/{self.pid}/status") as f:
            about = dict(line.split(":", 1) for line in f)
        return about["State"].split()[0] == "S", int(about["voluntary_ctxt_switches"])

    def asleep(self):
        """Waits until the program waits. It does so when it sleeps, and still the same sleep a little later."""

        def sleeps():
            if not self.is_running():
                fail(f"Your program ended with status {self.p.returncode} instead of waiting.")
            before = self.pauses()
            time.sleep(0.005)
            return before[0] and self.pauses() == before

        until(sleeps, "Your program does not sleep while it has nothing to do.")

    def ends(self, status):
        """Waits for the end of the program, which should have this status."""
        said = self.status()
        if said < 0:
            fail(f"Your program was ended by {signal.Signals(-said).name} instead of ending with status {status}.")
        if said != status:
            fail(f"Your program ended with status {said} instead of {status}.")


def brief(text):
    return repr(text) if len(text) <= 100 else f"{text[:40]!r}… with {len(text)} letters"


class Printer(Program):
    """A program that tells what it does, one line at a time."""

    def __init__(self, *args, **more):
        super().__init__(*args, stdout=subprocess.PIPE, **more)
        self.rest = b""

    def line(self, why="Your program prints nothing."):
        """The next line, without its end. If none comes, the test fails with this sentence."""
        end = time.monotonic() + patience
        while b"\n" not in self.rest:
            if not select.select([self.p.stdout], [], [], max(0, end - time.monotonic()))[0]:
                give_up(why + (f" Until now there is {self.rest!r}, without an end of the line." if self.rest else ""))
            if not (more := os.read(self.p.stdout.fileno(), 65536)):
                fail(f"{why} But its output is at its end." if not self.rest else f"The last line has no end: {self.rest!r}")
            self.rest += more
        line, _, self.rest = self.rest.partition(b"\n")
        return line.decode(errors="replace")

    def says(self, *lines, when=""):
        """Reads these lines, which should come next, in this order."""
        for want in lines:
            said = self.line(f"{when}Your program should print {brief(want)}.")
            if said != want:
                fail(f"{when}Your program should print {brief(want)}, but it prints {brief(said)}.")

    def silent(self, seconds, why):
        """Nothing may come for a while."""
        if self.rest or select.select([self.p.stdout], [], [], seconds)[0]:
            fail(f"{why}: {self.line()!r}")


def run(*args, within=0, why="Your program did not come to an end.", **more):
    """Runs the reader's program to its end. `within`: how many seconds a correct one may need. `why`: what to say when it
    goes on."""
    try:
        return subprocess.run([*PROGRAM, *map(str, args)], capture_output=True, timeout=max(patience, within), **more)
    except subprocess.TimeoutExpired:
        give_up(why)


class Output:
    """What a program writes into a pipe, line by line as it comes."""

    def __init__(self, pipe):
        self.fd, self.waiting, self.over = pipe.fileno(), b"", False

    def more(self, seconds):
        """Reads what is there within this time. False when nothing came."""
        if self.over or not select.select([self.fd], [], [], seconds)[0]:
            return False
        piece = os.read(self.fd, 65536)
        self.over = not piece
        self.waiting += piece
        return True

    def line(self):
        """The next line, without its line break."""
        end = time.monotonic() + patience
        while b"\n" not in self.waiting:
            if self.over:
                fail(f"Your program ended its output with {self.waiting.decode(errors='replace')!r} where a line was expected.")
            if not self.more(max(0, end - time.monotonic())) and time.monotonic() >= end:
                give_up(f"No line came from your program. Until then came {self.waiting.decode(errors='replace')!r}.")
        line, _, self.waiting = self.waiting.partition(b"\n")
        return line.decode(errors="replace")

    def skip(self, unwanted):
        """Leaves out lines like this one that may still have been on their way."""
        while (line := self.line()) == unwanted:
            pass
        self.waiting = line.encode() + b"\n" + self.waiting

    def is_silent(self, seconds=0.05):
        """Whether nothing comes for a while."""
        return not self.waiting and not self.more(seconds)

    def rest(self):
        """All lines until the program closes its output."""
        end = time.monotonic() + patience
        while not self.over:
            if not self.more(max(0, end - time.monotonic())) and not self.over and time.monotonic() >= end:
                give_up("Your program did not close its output.")
        lines, self.waiting = self.waiting.decode(errors="replace").splitlines(), b""
        return lines


class Line:
    """One end of a connection."""

    def __init__(self, s):
        self.s = s

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.s.close()

    def send(self, data):
        self.s.settimeout(patience)
        try:
            self.s.sendall(data)
        except TimeoutError:
            give_up("Your program does not take the bytes that are sent to it.")
        except OSError as e:
            fail(f"Your program closed the connection while bytes were sent to it ({e.strerror}).")

    def send_slowly(self, data, pause=0.002):
        """One byte at a time, each in a segment of its own."""
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        for i in range(len(data)):
            self.send(data[i : i + 1])
            time.sleep(pause)

    def some(self, most=65536, why="Nothing came from your program."):
        """What comes next, or nothing at the end."""
        self.s.settimeout(patience)
        try:
            return self.s.recv(most)
        except TimeoutError:
            give_up(why)
        except OSError as e:
            fail(f"Your program broke the connection ({e.strerror}).")

    def receive(self, n):
        """Exactly this many bytes."""
        got = bytearray()
        while len(got) < n:
            self.s.settimeout(patience)
            try:
                piece = self.s.recv(min(n - len(got), 1 << 20))
            except TimeoutError:
                give_up(f"Only {len(got)} of {n} bytes came from your program: {bytes(got[:24])!r}" if got else "Nothing came from your program.")
            except OSError as e:
                fail(f"Your program broke the connection after {len(got)} of {n} bytes ({e.strerror}).")
            if not piece:
                fail(f"Your program closed the connection after {len(got)} of {n} bytes: {bytes(got[:24])!r}")
            got += piece
        return bytes(got)

    def rest(self):
        """Everything until your program closes its side."""
        got, end = bytearray(), time.monotonic() + 5 * patience
        while True:
            if time.monotonic() > end:
                give_up(f"Your program goes on sending. Until now came {len(got)} bytes: {bytes(got[:24])!r}")
            self.s.settimeout(patience)
            try:
                piece = self.s.recv(1 << 20)
            except TimeoutError:
                give_up(f"Your program did not close the connection. Until then came {len(got)} bytes: {bytes(got[:24])!r}")
            except OSError as e:
                fail(f"Your program broke the connection after {len(got)} bytes ({e.strerror}).")
            if not piece:
                return bytes(got)
            got += piece

    def is_silent(self, seconds=0.05):
        """Whether nothing comes for a while, not even the end."""
        self.s.settimeout(seconds)
        try:
            self.s.recv(1, socket.MSG_PEEK)
            return False
        except TimeoutError:
            return True
        except OSError:
            return False  # it was broken off

    def finish(self):
        """Nothing more will be sent, but answers are still read."""
        try:
            self.s.shutdown(socket.SHUT_WR)
        except OSError:
            fail("Your program broke the connection.")

    def send_all_and_finish(self, data):
        """The last bytes and the end in one segment. Between two calls this process may have to wait for its turn, and a program
        that forgets its replies at the end would have sent them all by then."""
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_CORK, 1)
        self.send(data)
        self.finish()

    def reset(self):
        """Breaks the connection off, as a program that crashed would."""
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        self.s.close()


def connect(port, host="127.0.0.1", room=None):
    """A connection to the reader's program. `room` is the size of our receive buffer: a small one makes a slow reader."""
    s = socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET)
    if room:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, room)
    s.settimeout(patience)
    try:
        s.connect((host, port))
    except OSError as e:
        s.close()
        fail(f"No connection to your program on port {port} ({e.strerror or e}).")
    return Line(s)


class Listener:
    """A server of ours, for programs that connect to one."""

    def __init__(self, host="127.0.0.1", room=None, port=0):
        self.s = socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET)
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if room:
            self.s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, room)
        self.s.bind((host, port))
        self.s.listen()
        self.port = self.s.getsockname()[1]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.s.close()

    def accept(self):
        self.s.settimeout(patience)
        try:
            return Line(self.s.accept()[0])
        except TimeoutError:
            give_up("Your program did not connect.")


class Mailbox:
    """A place that sends and receives datagrams."""

    def __init__(self, host="127.0.0.1"):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind((host, 0))
        self.port = self.s.getsockname()[1]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.s.close()

    def send(self, data, port, host="127.0.0.1"):
        self.s.sendto(data, (host, port))

    def receive(self, why="No datagram came from your program."):
        """The next datagram and the port it came from."""
        end = time.monotonic() + patience
        while (left := end - time.monotonic()) > 0:
            self.s.settimeout(left)
            try:
                data, (_, port) = self.s.recvfrom(65536)
                return data, port
            except TimeoutError:
                break
            except ConnectionRefusedError:
                continue  # something we sent before found nobody
        give_up(why)

    def is_empty(self, seconds=0.05):
        """Whether no datagram comes for a while."""
        self.s.settimeout(seconds)
        try:
            self.s.recvfrom(1, socket.MSG_PEEK)
            return False
        except TimeoutError:
            return True


class Relay:
    """Lies between two programs that send datagrams. For each way a function gets every datagram with its number, from 1
    on, and returns the datagrams that go on in its place."""

    def __init__(self, port, there=lambda data, n: [data], back=lambda data, n: [data]):
        self.front, self.back = Mailbox(), Mailbox()
        self.port, self.to, self.ways = self.front.port, port, (there, back)
        self.over = False
        self.thread = threading.Thread(target=self.work, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.over = True
        self.back.send(b"", self.port)  # so that it wakes up
        self.thread.join()
        self.front.s.close()
        self.back.s.close()

    def work(self):
        count, sender = [0, 0], 0
        while True:
            for s in select.select([self.front.s, self.back.s], [], [])[0]:
                data, (_, port) = s.recvfrom(65536)
                if self.over:
                    return
                way = int(s is self.back.s)
                count[way] += 1
                if way == 0:
                    sender = port
                for one in self.ways[way](data, count[way]):
                    [self.back, self.front][way].send(one, [self.to, sender][way])


def same(got, want, what="bytes"):
    """Compares long data without printing all of it."""
    if got == want:
        return
    if len(got) != len(want):
        fail(f"{len(got)} {what} came instead of {len(want)}.")
    i = next(i for i in range(len(want)) if got[i] != want[i])
    fail(f"The {what} differ from number {i} on: {bytes(got[i : i + 8])!r} came instead of {bytes(want[i : i + 8])!r}.")


def preload(name, code):
    """An environment in which a program finds the functions of this C code before those of the system."""
    made = HERE / f"{name}-{zlib.crc32(code.encode()):08x}.so"
    if not made.exists():
        real = "#define _GNU_SOURCE\n#include <dlfcn.h>\n#define REAL(name) static __typeof__(name) *real; if (!real) real = (__typeof__(name) *)dlsym(RTLD_NEXT, #name)\n"
        subprocess.run(["gcc", "-shared", "-fPIC", "-w", "-x", "c", "-", "-o", made, "-ldl"], input=real + code, text=True, check=True)
    return {"LD_PRELOAD": str(made)}


STINGY = r"""
#include <errno.h>
#include <fcntl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
static size_t few(int fd, size_t n, size_t most) { struct stat st; return n > most && fstat(fd, &st) == 0 && S_ISSOCK(st.st_mode) ? most : n; }
static int not_now(int fd) { static unsigned calls; return NOT_NOW && fcntl(fd, F_GETFL) & O_NONBLOCK && calls++ % 2 ? (errno = EAGAIN, 1) : 0; }
ssize_t write(int fd, const void *b, size_t n) { REAL(write); return not_now(fd) ? -1 : real(fd, b, few(fd, n, 2)); }
ssize_t read(int fd, void *b, size_t n) { REAL(read); return real(fd, b, few(fd, n, 3)); }
ssize_t send(int fd, const void *b, size_t n, int f) { REAL(send); return not_now(fd) ? -1 : real(fd, b, few(fd, n, 2), f); }
ssize_t recv(int fd, void *b, size_t n, int f) { REAL(recv); return real(fd, b, few(fd, n, 3), f); }
"""


def stingy(not_now=False):
    """An environment in which a socket takes at most two bytes in one call, and gives at most three. With `not_now`, a
    socket that does not block refuses every other write with EAGAIN. That is fair to poll, which will tell again, but
    not to a program that waits for an edge."""
    return preload(f"stingy{not_now:d}", f"#define NOT_NOW {not_now:d}\n" + STINGY)


SLOW_DISK = r"""
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <time.h>
#include <unistd.h>
static int wait_for(int fd) {
    struct stat st;
    int file = fstat(fd, &st) == 0 && S_ISREG(st.st_mode);
    if (file) nanosleep(&(struct timespec){0, 40000000}, NULL);
    return file;
}
static void note(int fd) {
    struct stat st; char line[64];
    int log = fstat(fd, &st) == 0 ? open(getenv("SAVED"), O_WRONLY | O_APPEND | O_CREAT | O_CLOEXEC, 0644) : -1;
    if (log < 0) return;
    static ssize_t (*real)(int, const void *, size_t);
    if (!real) real = (__typeof__(real))dlsym(RTLD_NEXT, "write");
    real(log, line, snprintf(line, sizeof line, "%lu %ld\n", (unsigned long)st.st_ino, (long)st.st_size));
    close(log);
}
#define SLOW(kind, name, takes, ...) kind name takes { REAL(name); int file = wait_for(fd); kind r = real(__VA_ARGS__); \
    if (file && r >= 0 && (SYNC || fcntl(fd, F_GETFL) & O_DSYNC)) note(fd); return r; }
#define SYNC 0
SLOW(ssize_t, write, (int fd, const void *b, size_t n), fd, b, n)
SLOW(ssize_t, pwrite, (int fd, const void *b, size_t n, off_t at), fd, b, n, at)
SLOW(ssize_t, pwrite64, (int fd, const void *b, size_t n, off_t at), fd, b, n, at)
SLOW(ssize_t, writev, (int fd, const struct iovec *v, int n), fd, v, n)
#undef SYNC
#define SYNC 1
SLOW(int, fsync, (int fd), fd)
SLOW(int, fdatasync, (int fd), fd)
"""


class SlowDisk:
    """A disk that takes its time, so that nobody can say too early that something is on it. `env` is for the program."""

    def __init__(self, folder):
        self.log = pathlib.Path(folder) / ".saved"
        self.env = {**preload("slow_disk", SLOW_DISK), "SAVED": str(self.log)}

    def times(self):
        """How often something was saved until now."""
        return len(self.log.read_text().splitlines()) if self.log.exists() else 0

    def saved(self, path):
        """What of this file was there when it was last saved with fsync or fdatasync."""
        try:
            file, size = str(os.stat(path).st_ino), 0
            for line in self.log.read_text().splitlines():
                if line.split()[0] == file:
                    size = int(line.split()[1])
            return pathlib.Path(path).read_bytes()[:size]
        except FileNotFoundError:
            return b""

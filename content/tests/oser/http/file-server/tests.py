import os
import select
import signal
import time

import pytest
import serving
from serving import Line, Program, connect, fail, free_port, preload, same, until

LONG = 20000  # milliseconds that no test waits for
PICTURE = bytes(range(256)) * 8 + b"\r\n\r\nHTTP/1.1 200 OK\r\n\r\n"

# A file whose name begins with one of the names in the folder GATES is not opened before that name is gone.
SLOW = r"""
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static void gate(const char *path)
{
    const char *folder = getenv("GATES"), *name = strrchr(path, '/');
    if (!folder || !strstr(path, "site/") || !name) return;
    char at[4096]; snprintf(at, sizeof at, "%s%s", folder, name);
    while (access(at, F_OK) == 0) usleep(1000);
}
#define MODE va_list l; va_start(l, flags); int mode = flags & O_CREAT ? va_arg(l, int) : 0; va_end(l)
int open(const char *path, int flags, ...) { REAL(open); MODE; gate(path); return real(path, flags, mode); }
int open64(const char *path, int flags, ...) { REAL(open64); MODE; gate(path); return real(path, flags, mode); }
int openat(int at, const char *path, int flags, ...) { REAL(openat); MODE; gate(path); return real(at, path, flags, mode); }
int openat64(int at, const char *path, int flags, ...) { REAL(openat64); MODE; gate(path); return real(at, path, flags, mode); }
FILE *fopen(const char *path, const char *how) { REAL(fopen); gate(path); return real(path, how); }
FILE *fopen64(const char *path, const char *how) { REAL(fopen64); gate(path); return real(path, how); }
"""


@pytest.fixture
def site(tmp_path):
    folder = tmp_path / "site"
    folder.mkdir()
    (folder / "index.html").write_text("<h1>hello</h1>\n")
    (folder / "style.css").write_text("h1 { color: teal }\n")
    (folder / "logo.png").write_bytes(PICTURE)
    (tmp_path / "gates").mkdir()
    return folder


class Server(Program):
    """Your server, for this site. A file is slow as long as its gate is shut."""

    def __init__(self, site, time=LONG):
        self.port, self.gates = free_port(), site.parent / "gates"
        super().__init__(self.port, time, cwd=site.parent, env={"GATES": str(self.gates), **preload("slow", SLOW)})
        self.opens(self.port)

    def client(self, room=None):
        return Client(connect(self.port, room=room).s)

    def shut(self, name):
        (self.gates / name).touch()

    def open(self, name):
        (self.gates / name).unlink()

    def descriptors(self):
        return len(os.listdir(f"/proc/{self.pid}/fd"))


def request(method, target, *headers):
    return "".join(line + "\r\n" for line in (f"{method} {target} HTTP/1.1", "Host: demo.test", *headers, "")).encode()


class Client(Line):
    def ask(self, target, *headers, method="GET"):
        self.send(request(method, target, *headers))

    def head(self, what):
        """The first line and the headers of the next answer."""
        head = b""
        while not head.endswith(b"\r\n\r\n"):
            more = self.some(1, why=f"{what} is not answered. " + (f"Only this came: {head[:80]!r}" if head else "Nothing came."))
            if not more:
                fail(f"{what} is not answered. The connection was closed" + (f" after {head[:80]!r}." if head else "."))
            head += more
            if len(head) > 4000 or not b"HTTP/1.1 ".startswith(head[:9]):
                fail(f"{what} should be answered with a line that begins with HTTP/1.1, but this came: {head[:80]!r}")
        first, *lines = head.decode(errors="replace").split("\r\n")[:-2]
        headers = {name.lower(): value.strip() for name, _, value in (line.partition(":") for line in lines)}
        if not headers.get("content-length", "").isdigit():
            fail(f"The answer to {what} has no Content-Length: {head!r}")
        return first.split(" ", 1)[1], headers

    def gets(self, status, body=None, type=None, method="GET", what="The request"):
        said, headers = self.head(what)
        if not said.startswith(str(status)):
            fail(f"{what} should be answered with {status}, but the answer is {said}.")
        if type and headers.get("content-type", "").partition(";")[0] != type:
            fail(f"{what} is answered with the Content-Type {headers.get('content-type')} instead of {type}.")
        length = int(headers["content-length"])
        if body is not None and length != len(body):
            fail(f"The file has {len(body)} bytes, but the Content-Length is {length}.")
        if method != "HEAD":
            got = self.receive(length)
            if body is not None:
                same(got, body)

    def is_closed(self, why):
        """Nothing more comes, only the end."""
        if rest := self.rest():
            fail(f"{why}, but this comes: {rest[:80]!r}")

    def waits(self, why):
        if not self.is_silent():
            fail(f"{why}, but this comes: {self.some()[:80]!r}")


HELLO, STYLE = b"<h1>hello</h1>\n", b"h1 { color: teal }\n"


def test_three_pages_over_one_connection(site):
    with Server(site) as server, server.client() as client:
        for target, body, type in (("/", HELLO, "text/html"), ("/style.css", STYLE, "text/css"), ("/logo.png", PICTURE, "image/png")):
            client.ask(target)
            client.gets(200, body, type, what=f"GET {target}")


def test_a_missing_page_is_404_and_the_connection_goes_on(site):
    (site / "style.css").unlink()
    with Server(site) as server, server.client() as client:
        for target in ("/missing", "/style.css"):
            client.ask(target)
            client.gets(404, what=f"GET {target}, which is not there")
        client.ask("/")
        client.gets(200, HELLO)


def test_head_has_no_body_and_leaves_the_next_answer_in_its_place(site):
    with Server(site) as server, server.client() as client:
        for target, status, body in (("/", 200, HELLO), ("/missing", 404, None), ("/logo.png", 200, PICTURE)):
            client.ask(target, method="HEAD")
            client.gets(status, body, method="HEAD", what=f"HEAD {target}")
        client.ask("/")
        client.gets(200, HELLO, what="GET / after three HEAD")


def test_a_request_can_come_one_byte_at_a_time(site):
    with Server(site) as server, server.client() as client:
        client.send_slowly(request("GET", "/"), 0.001)
        client.gets(200, HELLO)


def test_requests_that_arrive_together_are_answered_in_their_order(site):
    with Server(site) as server, server.client() as client:
        client.send(request("GET", "/") + request("GET", "/missing") + request("HEAD", "/") + request("GET", "/logo.png") + request("GET", "/style.css")[:20])
        client.gets(200, HELLO, what="The first request")
        client.gets(404, what="The second request")
        client.gets(200, HELLO, method="HEAD", what="The third request")
        client.gets(200, PICTURE, what="The fourth request")
        client.waits("The fifth request is not complete yet")
        client.send(request("GET", "/style.css")[20:])
        client.gets(200, STYLE, what="The fifth request")


def test_after_connection_close_the_server_closes(site):
    with Server(site) as server, server.client() as client:
        client.ask("/", "Connection: close")
        client.gets(200, HELLO)
        client.is_closed("The client has asked for the end after this answer")


def test_a_client_that_sends_nothing_more_still_gets_its_answers(site):
    with Server(site) as server, server.client() as client:
        server.shut("index.html")
        client.send(request("GET", "/") + request("GET", "/style.css"))
        client.finish()
        client.waits("The file is not open yet")
        server.open("index.html")
        client.gets(200, HELLO, what="The first request")
        client.gets(200, STYLE, what="The second request")
        client.is_closed("There were two requests and two answers")


WITHOUT_END = (request("GET", "/", "X: " + "x" * 8192))[:8192]


@pytest.mark.parametrize("bytes_", [b"GET / HTTP/1.1\r\n\r\n", b"what is this\r\n\r\n", WITHOUT_END], ids=["no_host", "no_request", "too_long"])
def test_a_bad_request_is_400_and_the_end(site, bytes_):
    with Server(site) as server, server.client() as client:
        client.ask("/style.css")
        client.gets(200, STYLE)
        client.send(bytes_)
        client.gets(400, what="The bad request")
        client.is_closed("After a bad request nothing can be understood any more")


def test_a_slow_file_holds_up_nobody_else(site):
    with Server(site) as server, server.client() as slow, server.client() as other:
        server.shut("index.html")
        slow.ask("/")
        slow.waits("The file is not open yet")
        other.ask("/missing")
        other.gets(404, what="While another client waits for a slow file, a missing page")
        other.ask("/style.css")
        other.gets(200, STYLE, what="While another client waits for a slow file, another file")
        slow.waits("The file is not open yet")
        server.open("index.html")
        slow.gets(200, HELLO, what="The request for the slow file")


def test_the_requests_behind_a_slow_file_wait_for_their_turn(site):
    with Server(site) as server, server.client() as client:
        server.shut("index.html")
        client.send(request("GET", "/") + request("GET", "/missing"))
        client.waits("The first request has no answer yet")
        server.open("index.html")
        client.gets(200, HELLO, what="The first request")
        client.gets(404, what="The second request")


def test_a_late_file_does_not_go_to_the_next_client(site):
    with Server(site) as server:
        server.shut("index.html")
        server.shut("style.css")
        gone = server.client()
        gone.ask("/")
        gone.waits("The file is not open yet")
        gone.reset()
        time.sleep(0.05)  # so that the server can close it, and the next client gets its number
        with server.client() as client:
            client.ask("/style.css")
            client.waits("The file is not open yet")
            server.open("index.html")
            client.waits("The file of a client that has gone was opened")
            server.open("style.css")
            client.gets(200, STYLE, what="The request of the new client")
            client.waits("Its only request is answered")


def test_the_files_of_clients_that_have_gone_are_closed(site):
    with Server(site) as server:
        with server.client() as client:
            client.ask("/")
            client.gets(200, HELLO)
            before = server.descriptors()
        for _ in range(8):
            server.shut("index.html")
            with server.client() as gone:
                gone.ask("/")
                gone.waits("The file is not open yet")
                gone.reset()
            server.open("index.html")
        with server.client() as client:
            until(lambda: server.descriptors() <= before, "The files or sockets of clients that have gone stay open in your server.")
            client.ask("/")
            client.gets(200, HELLO)


def test_only_64_requests_wait_for_a_file(site):
    with Server(site) as server:
        server.shut("index.html")
        clients = [server.client() for _ in range(74)]
        try:
            for client in clients:
                client.ask("/")
            answered = lambda: select.select([c.s for c in clients], [], [], 0)[0]
            until(lambda: len(answered()) >= 10, "74 clients ask for a slow file, but they are not told 503 as soon as 64 wait.")
            time.sleep(0.05)
            told = answered()
            if len(told) != 10:
                fail(f"74 clients ask for a slow file. 10 of them should be told 503 at once, but {len(told)} get an answer.")
            for client in clients:
                if client.s in told:
                    client.gets(503, what="A request beyond the 64 that wait")
                    client.ask("/missing")
                    client.gets(404, what="The next request after a 503")
            server.open("index.html")
            for client in clients:
                if client.s not in told:
                    client.gets(200, HELLO, what="One of the 64 requests that waited")
            clients[0].ask("/style.css")
            clients[0].gets(200, STYLE)
        finally:
            for client in clients:
                client.s.close()


def test_a_hundred_clients_at_a_time(site):
    with Server(site) as server:
        clients = [server.client() for _ in range(100)]
        for client in clients:
            client.ask("/missing")
        for client in reversed(clients):
            client.gets(404)
            client.s.close()


BIG = bytes(range(251)) * 80000  # 20 MB, and no block of it begins like another one


def test_a_large_file_arrives_whole(site):
    (site / "logo.png").write_bytes(BIG)
    with Server(site) as server, server.client() as client:
        client.send(request("GET", "/logo.png") + request("GET", "/"))
        client.gets(200, BIG)
        client.gets(200, HELLO, what="The request after a large file")


def test_clients_that_read_nothing_cost_little(site):
    (site / "logo.png").write_bytes(BIG)
    with Server(site) as server, server.client() as other:
        other.ask("/")
        other.gets(200, HELLO)
        before = server.memory()
        slow = [server.client(room=4096) for _ in range(10)]
        for client in slow:
            client.ask("/logo.png")
        for client in slow:
            until(lambda: not client.is_silent(0.01), "Ten clients ask for a large file, and one of them gets nothing.")
        time.sleep(0.1)
        if (more := server.memory() - before) > 30:
            fail(f"Ten clients ask for a file of 20 MB and read nothing. Your server needs {more:.0f} MB more for them.")
        if server.busy(0.2) > 0.3:
            fail("Ten clients read nothing, and your server keeps a processor busy while it waits for them.")
        other.ask("/")
        other.gets(200, HELLO, what="While others read nothing, a request")
        slow[4].gets(200, BIG, what="When a slow client reads again, its request")
        for client in slow:
            client.s.close()


def test_a_client_that_goes_away_in_the_middle_of_a_file(site):
    (site / "logo.png").write_bytes(BIG)
    with Server(site) as server, server.client() as other:
        for _ in range(5):
            with server.client(room=4096) as client:
                client.ask("/logo.png")
                client.receive(100)
        other.ask("/")
        other.gets(200, HELLO, what="After others went away in the middle of a file, a request")


def test_a_client_that_goes_away_before_its_answer(site):
    """Its end is no news: it could have shut down its sending side only. The server learns the rest when it sends."""
    (site / "logo.png").write_bytes(BIG)
    with Server(site) as server:
        before = server.descriptors()
        server.shut("logo.png")
        with server.client() as client:
            client.ask("/logo.png")
            until(lambda: server.descriptors() > before, "Your server does not take a new client.")
            client.waits("The file is not open yet")
        server.open("logo.png")
        until(
            lambda: not server.is_running() or server.descriptors() <= before,
            "A client has gone while its file was opened. Its socket or its file stays open in your server.",
        )
        if not server.is_running():
            fail(f"A client has gone while its file was opened. {ended(server)} when it sent the answer.")


def ended(server):
    code = server.status()
    return f"Your server was ended by {signal.Signals(-code).name}" if code < 0 else f"Your server ended with status {code}"


def closes(client, start, time_, what):
    """The server closes this connection when the time is over, and not much earlier."""
    client.is_closed(what)
    took = (time.monotonic() - start) * 1000
    if took < time_ * 0.9:
        fail(f"{what}. The connection should be closed after {time_} ms, but it is after {took:.0f} ms.")


def test_a_silent_client_is_closed(site):
    with Server(site, 200) as server:
        start = time.monotonic()
        with server.client() as client:
            closes(client, start, 200, "The client sends nothing")


def test_bytes_that_trickle_in_do_not_buy_time(site):
    with Server(site, 200) as server:
        start = time.monotonic()
        with server.client() as client:
            for byte in request("GET", "/")[:30]:
                try:
                    client.s.send(bytes([byte]))
                except OSError:
                    break
                if not client.is_silent(0.03):
                    break
            else:
                fail("A client sends a byte every 30 ms and no complete request. After 900 ms it is still not closed, though the time is 200 ms.")
            took = (time.monotonic() - start) * 1000
            if took < 180:
                fail(f"The connection should be closed after 200 ms, but it is after {took:.0f} ms.")


def test_the_time_begins_again_after_each_answer(site):
    with Server(site, 300) as server, server.client() as client:
        for _ in range(4):
            time.sleep(0.1)
            client.ask("/")
            client.gets(200, HELLO, what="A request 100 ms after the last one, when 300 ms are allowed,")
        closes(client, time.monotonic(), 300, "The client sends nothing more")


def test_the_time_for_a_slow_file_does_not_count(site):
    with Server(site, 150) as server, server.client() as client:
        server.shut("index.html")
        client.ask("/")
        time.sleep(0.4)
        server.open("index.html")
        client.gets(200, HELLO, what="The request for a file that needs 400 ms, when a client has 150 ms,")


def test_a_client_that_takes_nothing_is_closed(site):
    (site / "logo.png").write_bytes(BIG)
    with Server(site, 200) as server, server.client(room=4096) as client:
        client.ask("/")
        client.gets(200, HELLO)
        before = server.descriptors()
        client.ask("/logo.png")
        until(lambda: not client.is_silent(0.01), "Nothing comes of a large file.")
        until(lambda: server.descriptors() < before, "A client takes nothing of its answer. The time is 200 ms, but its connection stays open.")


def test_a_slow_client_that_goes_on_reading_gets_everything(site):
    (site / "logo.png").write_bytes(BIG)
    with Server(site, 300) as server, server.client() as client:
        client.ask("/logo.png")
        _, headers = client.head("The request")
        got = bytearray()
        for _ in range(8):
            time.sleep(0.08)
            got += client.receive(2_000_000)
        got += client.receive(len(BIG) - len(got))
        same(got, BIG)


def test_a_server_with_nothing_to_do_uses_no_processor(site):
    with Server(site) as server, server.client() as client, server.client():
        client.ask("/")
        client.gets(200, HELLO)
        if server.busy(0.2) > 0.3:
            fail("Two clients are connected and ask for nothing, but your server keeps a processor busy.")
        server.shut("index.html")
        client.ask("/")
        client.waits("The file is not open yet")
        if server.busy(0.2) > 0.5:
            fail("A client waits for a slow file, and your server keeps a processor busy.")

import concurrent.futures
import pathlib
from contextlib import contextmanager

import pytest
from serving import Program, connect, fail, free_port, same, stingy, until

PAGE = "<!doctype html>\n<h1>Tea at six</h1>\n".encode()
BYTES = bytes(i * 7 % 251 for i in range(200_000))


@pytest.fixture
def folder(tmp_path):
    site = tmp_path / "site"
    (site / "more").mkdir(parents=True)
    (site / "index.html").write_bytes(PAGE)
    (site / "words.txt").write_bytes("tea, café\n".encode())
    (site / "bytes.png").write_bytes(BYTES)
    (site / "empty.css").write_bytes(b"")
    (site / "more/index.html").write_bytes(b"<p>more</p>\n")
    (tmp_path / "secret.txt").write_bytes(b"nobody may read this\n")
    return site


@contextmanager
def server(folder, env=None):
    port = free_port()
    with Program(folder, port, env=env).opens(port) as p:
        yield port, p


class Answer:
    def __init__(self, got):
        self.head, empty_line, self.body = got.partition(b"\r\n\r\n")
        if not empty_line:
            fail(f"No empty line ends the head of the answer. Every line before the body has to end with \\r\\n: {got[:80]!r}")
        first, *lines = self.head.decode("latin-1").split("\r\n")
        words = first.split(" ", 2)
        if not (len(words) > 1 and words[0] in ("HTTP/1.0", "HTTP/1.1") and words[1].isdigit()):
            fail(f"The first line of the answer should be like HTTP/1.0 200 OK, but it is {first!r}")
        self.status = int(words[1])
        self.lines = {name.strip().lower(): value.strip() for name, _, value in (line.partition(":") for line in lines)}

    def is_whole(self):
        size = self.lines.get("content-length")
        if size is None:
            fail("The answer has no Content-Length.")
        if size != str(len(self.body)):
            fail(f"Content-Length says {size}, but {len(self.body)} bytes come after the empty line.")
        return self


def ask(port, address, how=None, method="GET"):
    """The answer to a question as a browser puts it."""
    with connect(port) as line:
        (how or line.send)(f"{method} {address} HTTP/1.1\r\nHost: localhost:{port}\r\nAccept: */*\r\n\r\n".encode())
        return Answer(line.rest()).is_whole()


def test_the_address_of_the_folder_gives_its_index_html(folder):
    with server(folder) as (port, _):
        a = ask(port, "/")
        assert a.status == 200
        assert a.lines["content-type"].startswith("text/html")
        assert a.body == PAGE
        assert ask(port, "/more/").body == b"<p>more</p>\n"


def test_a_file_comes_with_its_kind(folder):
    with server(folder) as (port, _):
        a = ask(port, "/words.txt")
        assert (a.status, a.body.decode()) == (200, "tea, café\n")
        assert a.lines["content-type"].startswith("text/plain")
        assert ask(port, "/bytes.png").lines["content-type"] == "image/png"


def test_a_large_file_comes_byte_for_byte(folder):
    with server(folder) as (port, _):
        same(ask(port, "/bytes.png").body, BYTES)


def test_an_empty_file_is_an_answer_too(folder):
    with server(folder) as (port, _):
        a = ask(port, "/empty.css")
        assert (a.status, a.body) == (200, b"")


def test_what_is_not_there_is_404(folder):
    with server(folder) as (port, _):
        assert ask(port, "/dragon.html").status == 404
        assert ask(port, "/").status == 200, "and the server goes on"


def test_a_folder_is_no_file(folder):
    with server(folder) as (port, _):
        assert ask(port, "/more").status == 404


def test_nobody_gets_out_of_the_folder(folder):
    with server(folder) as (port, _):
        for address in ("/../secret.txt", "/more/../../secret.txt"):
            a = ask(port, address)
            assert b"nobody" not in a.body, f"{address} gives away a file that is not in the folder"
            assert a.status == 404


def test_what_stands_behind_a_question_mark_is_no_part_of_the_name(folder):
    with server(folder) as (port, _):
        assert ask(port, "/?word=tea").body == PAGE
        assert ask(port, "/words.txt?again").status == 200


def test_other_methods_are_405(folder):
    with server(folder) as (port, _):
        assert ask(port, "/words.txt", method="DELETE").status == 405
        assert ask(port, "/words.txt").status == 200, "the file is still there"


def test_what_is_no_question_is_400(folder):
    with server(folder) as (port, _):
        with connect(port) as line:
            line.send(b"hello\r\n\r\n")
            assert Answer(line.rest()).is_whole().status == 400


def test_a_question_can_come_in_pieces(folder):
    with server(folder) as (port, _):
        with connect(port) as line:
            line.send_slowly(b"GET /words.txt HTTP/1.1\r\nHost: localhost\r\n")
            if not line.is_silent():
                fail("Your server answers, or closes the connection, before the empty line has come.")
            line.send(b"\r\n")
            assert Answer(line.rest()).is_whole().status == 200


def test_when_only_a_few_bytes_go_at_a_time(folder):
    (folder / "short.txt").write_bytes(bytes(range(256)) * 3)
    with server(folder, stingy()) as (port, _):
        same(ask(port, "/short.txt").body, bytes(range(256)) * 3)


def test_a_visitor_who_says_nothing_holds_up_nobody(folder):
    with server(folder) as (port, _), connect(port), connect(port) as second:
        second.send(b"GET / HT")
        with connect(port) as line:
            line.send(b"GET / HTTP/1.0\r\n\r\n")
            got = line.some(why="While two visitors have not finished their questions, a third one gets no answer.")
            assert got.startswith(b"HTTP/1.")


def test_a_visitor_who_leaves_does_not_end_the_server(folder):
    with server(folder) as (port, _):
        for _ in range(5):
            line = connect(port)
            line.send(b"GET /bytes.png HTTP/1.0\r\n\r\n")
            line.reset()
        connect(port).s.close()  # and one who never asked
        assert ask(port, "/").status == 200


def test_many_visitors_at_once(folder):
    with server(folder) as (port, _), concurrent.futures.ThreadPoolExecutor(20) as many:
        got = list(many.map(lambda i: ask(port, ["/", "/words.txt", "/bytes.png", "/dragon"][i % 4]).status, range(60)))
    assert got == [200, 200, 200, 404] * 15


def test_no_child_is_left_behind(folder):
    with server(folder) as (port, p):
        for _ in range(10):
            ask(port, "/")

        def ended():
            """The children that have ended, and that nobody has asked about."""
            count = 0
            for of in pathlib.Path("/proc").glob("[0-9]*/stat"):
                try:
                    state, parent = of.read_text().rpartition(")")[2].split()[:2]
                except OSError:
                    continue
                count += state == "Z" and int(parent) == p.pid
            return count

        until(lambda: ended() == 0, lambda: f"{ended()} children have ended and still stand in the list of processes, as zombies.")

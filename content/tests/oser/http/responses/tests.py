import json
import os
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])
PICTURE = b"\x89PNG\r\n\x1a\n\x00\x00\r\n\r\n" + bytes(range(256)) * 40


@pytest.fixture
def site(tmp_path):
    (tmp_path / "site").mkdir()
    (tmp_path / "site/index.html").write_bytes(b"hello")
    (tmp_path / "site/style.css").write_bytes(b"p { color: red }\n")
    (tmp_path / "site/logo.png").write_bytes(PICTURE)
    (tmp_path / "secret.txt").write_bytes(b"nobody asked for this")
    return tmp_path


def ask(folder, method, route):
    """The first line, the headers and the body of the answer."""
    r = subprocess.run([*PROGRAM, method, route], cwd=folder, capture_output=True, timeout=10)
    head, blank, body = r.stdout.partition(b"\r\n\r\n")
    assert blank, f"there is no blank line in {r.stdout[:80]!r}"
    first, *lines = head.split(b"\r\n")
    assert b"\n" not in b"".join([first, *lines]), "every line of the head ends with \\r\\n"
    headers = {}
    for line in lines:
        name, colon, value = line.partition(b":")
        assert colon, f"{line!r} is no header"
        headers[name.decode().lower()] = value.strip().decode()
    return first.decode(), headers, body


def test_get_sends_the_five_bytes_of_the_file(site):
    first, headers, body = ask(site, "GET", "/")
    assert first == "HTTP/1.1 200 OK"
    assert headers["content-length"] == "5"
    assert body == b"hello"


def test_head_says_the_same_and_sends_no_body(site):
    for route in ("/", "/style.css", "/logo.png"):
        first, headers, body = ask(site, "HEAD", route)
        assert (first, headers) == ask(site, "GET", route)[:2]
        assert body == b""


def test_each_file_has_its_type(site):
    types = {route: ask(site, "GET", route)[1]["content-type"].split(";")[0] for route in ("/", "/style.css", "/logo.png")}
    assert types == {"/": "text/html", "/style.css": "text/css", "/logo.png": "image/png"}


def test_zero_bytes_and_blank_lines_are_bytes_like_all_others(site):
    _, headers, body = ask(site, "GET", "/logo.png")
    assert headers["content-length"] == str(len(PICTURE))
    assert body == PICTURE


def test_an_empty_file_is_a_page_too(site):
    (site / "site/index.html").write_bytes(b"")
    first, headers, body = ask(site, "GET", "/")
    assert first == "HTTP/1.1 200 OK"
    assert headers["content-length"] == "0"
    assert body == b""


def test_an_unknown_route_is_not_found(site):
    first, headers, body = ask(site, "GET", "/nothing")
    assert first == "HTTP/1.1 404 Not Found"
    assert headers["content-length"] == str(len(body))


def test_head_of_an_unknown_route_has_no_body_either(site):
    first, headers, body = ask(site, "HEAD", "/nothing")
    assert (first, headers) == ask(site, "GET", "/nothing")[:2]
    assert body == b""


@pytest.mark.parametrize("route", ["/index.html", "/site/index.html", "site/index.html", "/../secret.txt", "../secret.txt", "/secret.txt", "secret.txt", "/style.css/", "//", "/STYLE.CSS", "/etc/passwd", ""])
def test_a_route_cannot_choose_a_file(site, route):
    first, _, body = ask(site, "GET", route)
    assert first == "HTTP/1.1 404 Not Found"
    assert b"nobody asked" not in body and b"root:" not in body


def test_a_file_that_is_not_there_is_not_found(site):
    (site / "site/style.css").unlink()
    assert ask(site, "GET", "/style.css")[0] == "HTTP/1.1 404 Not Found"
    assert ask(site, "GET", "/")[0] == "HTTP/1.1 200 OK"


def test_three_megabytes_arrive_whole(site):
    large = os.urandom(3 << 20)
    (site / "site/logo.png").write_bytes(large)
    _, headers, body = ask(site, "GET", "/logo.png")
    assert headers["content-length"] == str(len(large))
    assert len(body) == len(large)
    assert body == large

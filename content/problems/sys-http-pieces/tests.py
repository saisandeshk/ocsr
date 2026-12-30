import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
BadRequest, Parser, Request, parse_head = (
    mod.BadRequest,
    mod.Parser,
    mod.Request,
    mod.parse_head,
)

GET = b"GET /a?b=c HTTP/1.0\r\nHost: x\r\n\r\n"
POST = b"POST /b HTTP/1.1\r\ncontent-LENGTH: 7\r\nX: \r\n\r\nab\r\n\r\nc"
STREAM = GET + POST + GET
REQUESTS = [
    Request("GET", "/a?b=c", {"host": "x"}, b""),
    Request("POST", "/b", {"content-length": "7", "x": ""}, b"ab\r\n\r\nc"),
    Request("GET", "/a?b=c", {"host": "x"}, b""),
]


def status(data, **limits):
    """The status of the first error in data, or None if there is no error."""
    parser = Parser(**limits)
    parser.feed(data)
    try:
        while parser.next():
            pass
    except BadRequest as error:
        return error.status


def test_a_head_is_cut_into_its_parts():
    head = b"PUT /x HTTP/1.1\r\nHost: a:80\r\nAccept:text\r\nLast-One: \t b c \t"
    headers = {"host": "a:80", "accept": "text", "last-one": "b c"}
    assert parse_head(head) == ("PUT", "/x", headers)
    assert parse_head(b"GET / HTTP/1.0") == ("GET", "/", {})
    assert parse_head(b"GET /\xe9 HTTP/1.0") == ("GET", "/\xe9", {})


def test_a_header_that_comes_twice_is_joined():
    head = b"GET / HTTP/1.1\r\nVia: a\r\nHost: h\r\nvia:b\r\nVIA:"
    assert parse_head(head)[2] == {"via": "a, b, ", "host": "h"}


def test_malformed_heads_are_refused():
    wrong = [b"", b"GET /", b"GET  / HTTP/1.1", b"GET / x HTTP/1.1", b" / HTTP/1.1"]
    wrong += [
        b"G / HTTP/1.1\r\n" + line for line in (b"a", b": b", b"a : b", b" a: b", b"")
    ]
    wrong += [
        b"G / HTTP/1.1\r\na: b\nc: d",
        b"G /\n HTTP/1.1",
        b"G / HTTP/1.1\r\na: b\r",
    ]
    for head in wrong:
        with pytest.raises(BadRequest) as caught:
            parse_head(head)
        assert caught.value.status == 400, head
    for version in (b"HTTP/2.0", b"http/1.1", b"HTTP/1.1x"):
        with pytest.raises(BadRequest) as caught:
            parse_head(b"GET / " + version + b"\r\nno header")
        assert caught.value.status == 505


def test_a_whole_request_comes_out_once():
    parser = Parser()
    assert parser.next() is None
    parser.feed(GET)
    assert parser.next() == REQUESTS[0]
    assert parser.next() is None


def test_several_requests_in_one_piece():
    parser = Parser()
    parser.feed(STREAM)
    assert [parser.next() for _ in range(4)] == [*REQUESTS, None]
    assert isinstance(parser.next(), type(None))


def test_every_way_to_cut_the_stream_gives_the_same():
    for size in range(1, len(STREAM)):
        parser, found = Parser(), []
        for i in range(0, len(STREAM), size):
            parser.feed(STREAM[i : i + size])
            while request := parser.next():
                found.append(request)
        assert found == REQUESTS, f"pieces of {size}"


def test_a_request_is_ready_with_its_last_byte():
    parser = Parser()
    parser.feed(POST[:-1])
    assert parser.next() is None
    parser.feed(POST[-1:])
    assert parser.next() == REQUESTS[1]


def test_the_length_must_be_one_plain_number():
    head = b"POST / HTTP/1.1\r\nContent-Length: "
    for length in (
        b"+5",
        b"-1",
        b"1_0",
        b"0x5",
        b"5 5",
        b"",
        b"5\r\nContent-Length: 5",
        b"\xb2",
    ):
        assert status(head + length + b"\r\n\r\nhello") == 400, length
    assert status(head + b"005\r\n\r\nhello") is None
    encoding = b"\r\nTransfer-Encoding: chunked\r\n\r\n"
    assert status(head + b"5" + encoding) == status(head + b"x" + encoding) == 501


def test_a_head_that_is_too_long_is_noticed_early():
    n = len(GET)
    assert status(GET, max_head=n) is None
    assert status(GET, max_head=n - 1) == 431
    assert status(b"a" * 99, max_head=100) is None
    assert status(b"a" * 100, max_head=100) == 431
    assert status(GET + b"a" * n, max_head=n) == 431


def test_a_body_that_is_too_long_is_refused_before_it_comes():
    head = b"POST / HTTP/1.1\r\nContent-Length: "
    assert status(head + b"11\r\n\r\n", max_body=10) == 413
    assert status(head + b"10\r\n\r\n", max_body=10) is None


def test_a_request_without_a_first_line_is_refused():
    assert status(b"\r\n\r\n") == 400


def test_an_error_stays_and_earlier_requests_are_kept():
    parser = Parser()
    parser.feed(GET + b"nonsense\r\n\r\n" + GET)
    assert parser.next() == REQUESTS[0]
    for _ in range(3):
        with pytest.raises(BadRequest) as caught:
            parser.next()
        assert caught.value.status == 400
        parser.feed(GET)


def test_a_large_body_in_small_pieces_takes_linear_time():
    parser = Parser(max_body=10**7)
    parser.feed(b"POST / HTTP/1.1\r\nContent-Length: 5000000\r\n\r\n")
    begin = time.thread_time()
    for _ in range(5000):
        assert parser.next() is None
        parser.feed(b"x" * 1000)
    assert parser.next().body == b"x" * 5_000_000
    assert time.thread_time() - begin < 1

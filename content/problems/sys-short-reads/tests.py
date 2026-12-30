import random
import time

from _load import load_solution

mod = load_solution(__file__)
read_exactly, Reader = mod.read_exactly, mod.Reader


class Source:
    """Hands out the pieces one by one. Reading beyond the last one is an error."""

    def __init__(self, *pieces, ends=True):
        self.pieces = [*pieces, b""] if ends else list(pieces)
        self.asked = []

    def __call__(self, n):
        assert self.pieces, "read was called although nothing more will come"
        self.asked.append(n)
        piece = self.pieces.pop(0)
        if piece is None:
            raise InterruptedError
        if len(piece) > n:
            self.pieces.insert(0, piece[n:])
        return piece[:n]


def test_read_exactly_asks_again_for_the_rest():
    source = Source(b"abc", b"d", b"efghij")
    assert read_exactly(source, 6) == b"abcdef"
    assert source.asked == [6, 3, 2]
    assert read_exactly(source, 0) == b""
    assert read_exactly(source, 3) == b"ghi"
    assert source.asked == [6, 3, 2, 3]


def test_read_exactly_gives_less_only_at_the_end():
    assert read_exactly(Source(b"ab", b"c"), 10) == b"abc"
    assert read_exactly(Source(), 10) == b""


def test_an_interrupted_call_is_repeated():
    source = Source(None, b"ab", None, None, b"cd\n", None)
    assert read_exactly(source, 3) == b"abc"
    assert Reader(source).line() == b"d\n"
    reader = Reader(Source(None, b"ab", None, b"\ncd", None))
    assert [reader.line(), reader.exactly(9)] == [b"ab\n", b"cd"]


def test_lines_come_with_their_newline():
    reader = Reader(Source(b"one\ntwo\n\nlast"))
    assert [reader.line() for _ in range(6)] == [
        b"one\n",
        b"two\n",
        b"\n",
        b"last",
        b"",
        b"",
    ]


def test_the_buffer_saves_calls():
    source = Source(b"a\nb\nc\nd", b"\n")
    reader = Reader(source, size=50)
    assert [reader.line(), reader.line(), reader.exactly(2)] == [b"a\n", b"b\n", b"c\n"]
    assert source.asked == [50]
    assert reader.line() == b"d\n"
    assert source.asked == [50, 50]


def test_nothing_is_read_beyond_a_complete_answer():
    reader = Reader(Source(b"hel", b"lo\n", ends=False))
    assert reader.line() == b"hello\n"
    reader = Reader(Source(b"12", b"345", ends=False))
    assert [reader.exactly(4), reader.exactly(1), reader.exactly(0)] == [
        b"1234",
        b"5",
        b"",
    ]
    reader = Reader(Source(b"abc", b"def", ends=False))
    assert reader.line(limit=5) == b"abcde"
    assert Reader(Source(b"abcde", ends=False)).line(limit=5) == b"abcde"


def test_a_long_line_comes_in_pieces():
    reader = Reader(Source(b"abcdefg\nhi\n"), size=3)
    assert [reader.line(4) for _ in range(5)] == [b"abcd", b"efg\n", b"hi\n", b"", b""]
    reader = Reader(Source(b"abc\n"))
    assert [reader.line(3), reader.line(3)] == [b"abc", b"\n"]


def test_the_end_is_not_asked_for_twice():
    source = Source(b"ab")
    reader = Reader(source, size=9)
    assert [reader.line(), reader.line(), reader.exactly(3)] == [b"ab", b"", b""]
    assert source.asked == [9, 9]


def test_random_pieces_give_every_byte_once():
    rng = random.Random(6)
    for _ in range(100):
        data = bytes(rng.choice(b"ab\n") for _ in range(200))
        cuts = sorted(rng.sample(range(1, 200), 30))
        pieces = [data[i:j] for i, j in zip([0, *cuts], [*cuts, 200])]
        reader, at = Reader(Source(*pieces), size=rng.randint(1, 20)), 0
        while at < 200:
            n = rng.randint(1, 12)
            if rng.random() < 0.5:
                part, right = reader.exactly(n), data[at : at + n]
            else:
                part, right = reader.line(n), data[at:].split(b"\n")[0][: n - 1]
                right += data[at + len(right) : at + len(right) + 1]
            assert part == right
            at += len(part)


def test_a_line_of_five_million_bytes_takes_linear_time():
    piece = b"x" * 1000
    source = Source(*[piece] * 5000, b"\nrest")
    begin = time.thread_time()
    assert len(Reader(source, size=1000).line(10**7)) == 5_000_001
    assert time.thread_time() - begin < 1

import random

from _load import load_solution

mod = load_solution(__file__)
Piece, describe, join, wc = mod.Piece, mod.describe, mod.join, mod.wc


def counts(data):
    """The same three numbers from Python's own split."""
    return data.count(b"\n"), len(data.split()), len(data)


def random_text(rng, n):
    return bytes(rng.choices(b"ab \n\t", weights=[4, 4, 2, 1, 1], k=n))


def test_one_piece_and_its_two_ends():
    assert describe(b"one two\n") == Piece(1, 2, 8, True, False)
    assert describe(b" one two") == Piece(0, 2, 8, False, True)
    assert describe(b"x") == Piece(0, 1, 1, True, True)


def test_white_space_alone_has_no_words():
    assert describe(b" \t\n\v\f\r") == Piece(1, 0, 6, False, False)
    assert describe(b"") == Piece(0, 0, 0, False, False)


def test_a_word_that_was_cut_counts_once():
    assert join(describe(b"th"), describe(b"ree")) == describe(b"three")
    assert join(describe(b"a th"), describe(b"ree b")).words == 3


def test_a_border_between_two_words_loses_nothing():
    for a, b in [(b"one ", b"two"), (b"one", b" two"), (b"one\n", b"\ntwo")]:
        assert join(describe(a), describe(b)) == describe(a + b)


def test_an_empty_piece_changes_nothing():
    empty = describe(b"")
    for data in (b"word", b" x ", b"\n", b""):
        piece = describe(data)
        assert join(piece, empty) == piece == join(empty, piece)
    assert wc([b"th", b"", b"ree"]) == (0, 1, 5)
    assert wc([]) == (0, 0, 0) and wc([b"", b""]) == (0, 0, 0)


def test_every_way_to_cut_a_text_in_three():
    text = b"to be\tor  not\nto be\n\nthat is"
    for i in range(len(text) + 1):
        for j in range(i, len(text) + 1):
            assert wc([text[:i], text[i:j], text[j:]]) == (3, 8, len(text))


def test_a_text_in_single_bytes():
    rng = random.Random(0)
    for _ in range(50):
        data = random_text(rng, rng.randint(0, 40))
        assert wc([data[i : i + 1] for i in range(len(data))]) == counts(data)


def test_the_order_of_joining_does_not_matter():
    rng = random.Random(1)
    for _ in range(300):
        texts = [random_text(rng, rng.randint(0, 4)) for _ in range(3)]
        a, b, c = map(describe, texts)
        whole = describe(b"".join(texts))
        assert join(join(a, b), c) == whole == join(a, join(b, c))


def test_a_long_text_in_uneven_pieces():
    rng = random.Random(2)
    data = random_text(rng, 50_000)
    cuts = sorted(rng.choices(range(len(data)), k=40))
    pieces = [data[i:j] for i, j in zip([0, *cuts], [*cuts, len(data)])]
    assert wc(pieces) == counts(data)

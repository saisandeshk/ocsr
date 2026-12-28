import unicodedata

from _load import load_solution

mod = load_solution(__file__)
same_text, cut = mod.same_text, mod.cut

TWO = "cafe\u0301"  # an e and a mark
ONE = "caf\u00e9"


def whole(text):
    """The text in pieces: a letter with its marks each."""
    pieces = []
    for c in text:
        if pieces and unicodedata.combining(c):
            pieces[-1] += c
        else:
            pieces.append(c)
    return pieces


def by_hand(text, limit):
    kept = ""
    for piece in whole(text):
        if len((kept + piece).encode()) > limit:
            break
        kept += piece
    return kept


def test_equal_and_different_words():
    assert (
        same_text("tea", "tea") and not same_text("tea", "team") and same_text("", "")
    )


def test_both_ways_to_write_an_accent():
    assert same_text(ONE, TWO) and same_text(
        "\u00c5ngstr\u00f6m", "A\u030angstro\u0308m"
    )


def test_an_accent_makes_a_difference():
    assert not same_text("cafe", ONE) and not same_text("cafe", TWO)


def test_capital_letters_do_not_count():
    assert same_text("Straße", "STRASSE") and same_text("CAFE\u0301", ONE)
    assert same_text("ΣΊΣΥΦΟΣ", "σίσυφος")


def test_plain_letters_are_cut_at_the_limit():
    assert [cut("house", n) for n in (0, 1, 4, 5, 9)] == [
        "",
        "h",
        "hous",
        "house",
        "house",
    ]


def test_no_cut_inside_the_bytes_of_a_letter():
    assert [cut("日本", n) for n in range(7)] == ["", "", "", "日", "日", "日", "日本"]
    assert cut("a🙂b", 4) == "a" and cut("a🙂b", 5) == "a🙂"


def test_a_letter_does_not_lose_its_mark():
    assert (
        cut(TWO, 4) == "caf"
        and cut(TWO, 5) == "caf"
        and cut(TWO, 6) == TWO
        and cut(TWO + "s", 6) == TWO
    )


def test_several_marks_stay_with_their_letter():
    text = "ae\u0323\u0302b"  # an e with a dot below and a hat
    assert [cut(text, n) for n in range(1, 8)] == [
        "a",
        "a",
        "a",
        "a",
        "a",
        "ae\u0323\u0302",
        text,
    ]


def test_many_texts_agree_with_a_walk_from_letter_to_letter():
    for text in (
        TWO * 3,
        "Zoë e\u0301te\u0301 日本 🙂",
        "\u0301abc",
        "x\u0301\u0301\u0301y",
    ):
        for limit in range(len(text.encode()) + 2):
            assert cut(text, limit) == by_hand(text, limit)

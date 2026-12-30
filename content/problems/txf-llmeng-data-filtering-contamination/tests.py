from solution import clean, faults

GOOD = "The keeper of the lighthouse had to climb the stairs with a lamp and a book. "


def page(lines):
    return "\n".join(lines)


def test_a_plain_story_has_no_fault():
    assert faults(GOOD * 5) == []


def test_a_page_needs_fifty_words():
    words = (GOOD * 9).split()
    assert faults(" ".join(words[:49])) == ["length"]
    assert faults(" ".join(words[:50])) == []


def test_words_can_be_too_short_and_too_long():
    assert faults("to be a I of x " * 10) == ["word length"]
    assert faults("the and extraordinarilycomplicated incomprehensibilities " * 20) == [
        "word length"
    ]


def test_a_fifth_of_the_words_may_be_without_letters():
    assert faults(("the and with that 12345 " * 20)) == []
    assert faults(("the and with that 12345 " * 20) + "67890") == ["symbols"]
    # A word with one letter in it is a word
    assert faults("the and with that 1234x " * 20 + "5678y") == []


def test_lines_that_are_cut_off_are_counted_and_not_words():
    lines = [GOOD] * 7 + ["and that was the end of ..."] * 3
    assert faults(page(lines)) == []
    assert faults(page([*lines, "to be continued with the rest …  "])) == ["cut lines"]


def test_a_page_of_nothing_but_points_is_a_list():
    points = [
        "- the first thing to do with that",
        "  * and the second one of them",
        "• have the third",
    ]
    assert faults(page(points * 6)) == ["lists"]
    assert faults(page([GOOD] * 2 + points * 6)) == []
    # Empty lines do not make the share smaller
    assert faults("\n\n\n".join(points * 6)) == ["lists"]
    assert faults("\n   \n".join(points * 6)) == ["lists"]


def test_a_text_without_common_words_has_a_fault():
    names = "Berlin Madrid Lisbon Vienna Warsaw Dublin Athens Prague Zagreb Riga "
    assert faults(names * 6) == ["stop words"]
    assert faults(names * 6 + "THE") == ["stop words"]
    assert faults(names * 6 + "The and, of") == []


def test_an_empty_page_has_two_faults():
    assert faults("") == faults(" \n\n ") == ["length", "stop words"]


def test_only_pages_with_a_single_fault_count_for_a_rule():
    pages = [GOOD * 5, GOOD, "", GOOD * 6, "to be a I of x " * 10, GOOD * 2]
    kept, alone = clean(iter(pages))
    assert kept == [GOOD * 5, GOOD * 6]
    assert alone == {
        "length": 2,
        "word length": 1,
        "symbols": 0,
        "cut lines": 0,
        "lists": 0,
        "stop words": 0,
    }

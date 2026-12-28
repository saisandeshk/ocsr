import time

import pytest

from _load import load_solution

replace_spans = load_solution(__file__).replace_spans


def test_one_part_is_replaced():
    assert replace_spans("a cat sat", [(2, 5, "dog")]) == "a dog sat"


def test_positions_belong_to_the_old_text():
    assert (
        replace_spans("one two three", [(0, 3, "first"), (4, 7, "2"), (8, 13, "third")])
        == "first 2 third"
    )


def test_the_order_of_the_changes_does_not_matter():
    changes = [(8, 13, "3"), (0, 3, "eleven"), (4, 7, "")]
    before = list(changes)
    assert replace_spans("one two three", changes) == "eleven  3" and changes == before


def test_nothing_to_replace_and_an_empty_text():
    assert (
        replace_spans("same", []) == "same"
        and replace_spans("", [(0, 0, "new")]) == "new"
    )


def test_putting_in_takes_nothing_away():
    assert replace_spans("ac", [(1, 1, "b"), (2, 2, "d"), (0, 0, ">")]) == ">abcd"


def test_changes_that_touch_are_fine():
    assert replace_spans("abcdef", [(0, 2, "X"), (2, 5, "YZ"), (5, 6, "")]) == "XYZ"
    assert replace_spans("abcdef", [(0, 2, "X"), (2, 2, "-"), (3, 4, "Y")]) == "X-cYef"


def test_changes_that_overlap_are_an_error():
    for changes in ([(0, 3, "x"), (2, 4, "y")], [(4, 5, "y"), (1, 6, "x")]):
        with pytest.raises(ValueError):
            replace_spans("abcdef", changes)


def test_forty_thousand_changes_in_a_long_text():
    text = "0123456789" * 200_000
    changes = [(i * 50, i * 50 + 3, "abcd") for i in range(40_000)]
    began = time.process_time()
    got = replace_spans(text, changes)
    assert time.process_time() - began < 2, "the whole text was copied for each change"
    assert len(got) == 2_040_000 and got == ("abcd3456789" + "0123456789" * 4) * 40_000

import pytest
from solution import variety


def test_a_text_that_repeats_a_word_has_a_low_share():
    within, across = variety([["a", "b", "a", "a"]], 1)
    assert within == pytest.approx(0.5)
    assert across == pytest.approx(0.5)


def test_pairs_of_words_are_counted_and_not_words():
    # ab, ba, ab, bc: three different ones of four
    assert variety([["a", "b", "a", "b", "c"]], 2)[0] == pytest.approx(3 / 4)


def test_the_same_text_three_times_is_seen_only_across():
    within, across = variety([["x", "y", "z"]] * 3, 1)
    assert within == pytest.approx(1.0)
    assert across == pytest.approx(1 / 3)


def test_within_is_an_average_over_texts_and_not_over_pieces():
    # 1.0 for the short one and 0.25 for the long one, no matter how long they are
    assert variety([[1, 2], [5, 5, 5, 5]], 1)[0] == pytest.approx((1 + 0.25) / 2)


def test_a_piece_never_reaches_into_the_next_text():
    # ab and cd are all there is. Joined, there would be bc as well.
    assert variety([["a", "b"], ["c", "d"], ["a", "b"]], 2) == pytest.approx(
        (1.0, 2 / 3)
    )


def test_a_text_that_is_too_short_does_not_count():
    assert variety([["a"], ["a", "b", "a", "b"], []], 2) == pytest.approx(
        (2 / 3, 2 / 3)
    )


def test_nothing_long_enough_gives_two_zeros():
    assert variety([["a", "b"], []], 3) == (0.0, 0.0)
    assert variety([], 1) == (0.0, 0.0)


def test_the_last_piece_of_a_text_is_counted_too():
    assert variety([[1, 1, 1, 2]], 2) == pytest.approx((2 / 3, 2 / 3))

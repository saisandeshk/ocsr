import pytest
from _load import load_solution

Span = load_solution(__file__).Span


def test_a_span_has_two_ends():
    span = Span(2, 5)
    assert (span.start, span.stop) == (2, 5)
    with pytest.raises(ValueError):
        Span(5, 2)


def test_it_shows_how_to_make_it_again():
    assert repr(Span(2, 5)) == str(Span(2, 5)) == "Span(2, 5)" and eval(
        repr(Span(2, 5))
    ) == Span(2, 5)


def test_its_length_and_what_is_in_it():
    span = Span(2, 5)
    assert len(span) == 3 and [i in span for i in (1, 2, 4, 5)] == [
        False,
        True,
        True,
        False,
    ]


def test_one_can_walk_through_it_again_and_again():
    span = Span(2, 5)
    assert list(span) == [2, 3, 4] and list(span) == [2, 3, 4]
    assert ["abcdef"[i] for i in span] == ["c", "d", "e"]


def test_the_same_stretch_is_equal():
    assert (
        Span(2, 5) == Span(2, 5)
        and Span(2, 5) != Span(2, 6)
        and Span(1, 5) != Span(2, 5)
    )


def test_something_else_is_not_equal():
    assert (
        Span(2, 5) != (2, 5) and Span(2, 5) != "Span(2, 5)" and not Span(2, 5) == None
    )  # noqa: E711


def test_another_class_may_know_more():
    class Anything:
        def __eq__(self, other):
            return True

    assert Span(1, 2) == Anything()


def test_equal_spans_are_one_in_a_set():
    assert len({Span(1, 2), Span(1, 2), Span(1, 3)}) == 2
    assert {Span(1, 2): "name"}[Span(1, 2)] == "name"


def test_what_two_have_in_common():
    assert Span(2, 5) & Span(4, 9) == Span(4, 5) and Span(4, 9) & Span(2, 5) == Span(
        4, 5
    )
    assert Span(0, 9) & Span(3, 4) == Span(3, 4)


def test_neighbors_have_nothing_in_common():
    assert Span(2, 5) & Span(5, 9) is None and Span(2, 5) & Span(7, 9) is None


def test_an_empty_span():
    empty = Span(4, 4)
    assert len(empty) == 0 and list(empty) == [] and 4 not in empty
    assert (
        empty & Span(0, 9) is None
        and Span(0, 9) & empty is None
        and empty == Span(4, 4)
    )


def test_a_partner_of_another_kind_is_an_error():
    with pytest.raises(TypeError):
        Span(1, 2) & (1, 2)

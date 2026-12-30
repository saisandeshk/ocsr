import math

import pytest

from _load import load_solution

mod = load_solution(__file__)
gain, annotate = mod.gain, mod.annotate
E = math.e


def call(at, name, answered, without=(1 / E,), unanswered=(1 / E,), answer="x"):
    return {
        "at": at,
        "call": name,
        "answer": answer,
        "without": list(without),
        "unanswered": list(unanswered),
        "answered": list(answered),
    }


def test_the_first_token_counts_a_third():
    assert gain([1 / E], [1 / E], [1.0]) == pytest.approx(5 / 15)
    assert gain([1.0, 1 / E], [1.0, 1 / E], [1.0, 1.0]) == pytest.approx(4 / 15)


def test_all_five_weights_add_up_to_one():
    low = [E**-2] * 5
    assert gain(low, low, [1 / E] * 5) == pytest.approx(1)


def test_the_sixth_token_does_not_count():
    assert gain(
        [0.5] * 5 + [0.001], [0.5] * 5 + [0.001], [0.5] * 5 + [1.0]
    ) == pytest.approx(0)


def test_the_better_one_of_both_is_compared():
    assert gain([0.01], [0.9], [0.9]) == pytest.approx(0) and gain(
        [0.9], [0.01], [0.9]
    ) == pytest.approx(0)


def test_an_answer_can_make_it_worse():
    assert gain([1.0], [0.5], [1 / E]) == pytest.approx(-1 / 3)


def test_a_call_is_written_into_the_text():
    assert (
        annotate("a b", [call(2, "F(1)", [1.0], answer="7")], 0.3) == "a [F(1) -> 7] b"
    )


def test_calls_that_help_too_little_are_left_out():
    c = call(0, "F()", [1.0])
    assert (
        annotate("a", [c], 0.34) == "a"
        and annotate("a", [c], 0.33) == "[F() -> x] a"
        and annotate("a", [], 0) == "a"
    )


def test_a_call_that_gains_exactly_enough_is_kept():
    # The answer changes nothing, so the gain is 0.
    assert annotate("a", [call(0, "F()", [1 / E])], 0) == "[F() -> x] a"


def test_positions_belong_to_the_original_text():
    calls = [call(2, "B()", [1.0]), call(0, "A()", [1.0]), call(4, "C()", [1.0])]
    assert annotate("a b c", calls, 0.1) == "[A() -> x] a [B() -> x] b [C() -> x] c"


def test_one_call_for_each_place_and_the_best():
    calls = [
        call(0, "A()", [0.6]),
        call(0, "B()", [0.9]),
        call(0, "C()", [0.9]),
        call(0, "D()", [0.7]),
    ]
    assert annotate("t", calls, 0.01) == "[B() -> x] t"

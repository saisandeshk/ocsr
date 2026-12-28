import pytest

from _load import load_solution

mod = load_solution(__file__)
busy, waited = mod.busy, mod.waited


def test_busy_adds_up_what_ran_at_the_same_time():
    assert (
        busy([("a", 0, 2), ("b", 1, 5), ("a", 1, 4)]) == pytest.approx({"a": 5, "b": 4})
        and busy([]) == {}
    )


def test_one_after_the_other_is_waited_for():
    assert waited([("a", 0, 2), ("b", 2, 5), ("a", 5, 6)]) == pytest.approx(
        {"a": 3, "b": 3}
    )


def test_of_two_at_once_only_the_later_end_counts():
    assert waited([("fast", 0, 2), ("slow", 0, 7)]) == pytest.approx({"slow": 7})
    assert waited([("slow", 0, 7), ("fast", 5, 6), ("last", 7, 8)]) == pytest.approx(
        {"slow": 7, "last": 1}
    )


def test_gaps_belong_to_nothing():
    assert waited([("a", 1, 2), ("b", 4, 5)]) == pytest.approx(
        {"a": 1, "b": 1, "nothing": 3}
    )


def test_a_span_that_has_not_ended_was_not_waited_for():
    # When c began, b was still at work. So c waited for a, which had ended.
    assert waited([("a", 0, 3), ("b", 2, 6), ("c", 4, 9)]) == pytest.approx(
        {"a": 3, "c": 5, "nothing": 1}
    )


def test_equal_ends_take_the_earlier_start():
    assert waited([("short", 3, 5), ("long", 1, 5)]) == pytest.approx(
        {"long": 4, "nothing": 1}
    )


def test_the_order_of_the_log_does_not_matter():
    spans = [("a", 0, 2), ("b", 2, 6), ("c", 2, 11), ("b", 6, 9), ("a", 11.5, 14)]
    want = {"a": 4.5, "c": 9, "nothing": 0.5}
    assert waited(spans) == pytest.approx(want) and waited(
        spans[::-1]
    ) == pytest.approx(want)


def test_the_parts_add_up_to_the_whole_time():
    import random

    rng = random.Random(3)
    for _ in range(50):
        spans = []
        for _ in range(rng.randint(1, 12)):
            start = rng.randint(0, 30)
            spans.append((rng.choice("abcd"), start, start + rng.randint(1, 9)))
        assert sum(waited(spans).values()) == pytest.approx(max(x[2] for x in spans))


def test_an_empty_log_took_no_time():
    assert waited([]) == {}

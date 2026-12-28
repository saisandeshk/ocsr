import random

from _load import load_solution

mod = load_solution(__file__)
outages, longest = mod.outages, mod.longest


def read(text):
    """'1011' as answers, one after the other, and only once."""
    return (letter == "1" for letter in text)


def test_one_outage_in_the_middle():
    assert outages([True, False, False, True]) == [(1, 3)]


def test_an_outage_at_the_start_and_two_of_one_minute():
    assert outages([False, True, False, True, False, False, True]) == [
        (0, 1),
        (2, 3),
        (4, 6),
    ]


def test_the_outage_that_is_still_going_on():
    assert outages([True, False, False]) == [(1, 3)] and outages([False]) == [(0, 1)]


def test_no_outage_and_no_minutes():
    assert outages([True] * 5) == [] and outages([]) == [] and outages(iter([])) == []


def test_answers_that_come_only_once():
    assert outages(read("0110100")) == [(0, 1), (3, 4), (5, 7)] and longest(
        read("0110100")
    ) == (5, 7)


def test_the_earliest_of_equal_ones_is_the_longest():
    assert longest(read("1001100101")) == (1, 3) and longest(read("01001001")) == (2, 4)


def test_the_longest_of_none_is_none():
    assert longest([True, True]) is None and longest(iter([])) is None


def test_the_stretches_give_back_the_whole_log():
    rng = random.Random(0)
    for n in range(40):
        up = [rng.random() < 0.6 for _ in range(n)]
        pairs = outages(up)
        away = {minute for start, stop in pairs for minute in range(start, stop)}
        assert [minute not in away for minute in range(n)] == up
        # Between two of them there is at least one minute with an answer.
        assert all(a[1] < b[0] for a, b in zip(pairs, pairs[1:]))

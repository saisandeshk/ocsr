import itertools
import random

import pytest

from _load import load_solution

plan = load_solution(__file__).plan


def test_only_those_who_are_worth_it():
    who, cost = plan([0.5, 0.05, 0.3], night=1, live=5, room=10)
    assert who == [0, 2] and cost == pytest.approx(2 + 0.25)


def test_on_the_line_it_is_done_live():
    assert plan([0.25, 0.5], night=1, live=4, room=5)[0] == [1]


def test_little_room_goes_to_the_most_likely():
    who, cost = plan([0.4, 0.9, 0.6, 0.8], night=0.1, live=1, room=2)
    assert who == [1, 3] and cost == pytest.approx(0.2 + 1.0)


def test_equal_chances_take_the_smaller_numbers():
    assert plan([0.2, 0.7, 0.7, 0.7], night=0.1, live=1, room=2)[0] == [1, 2]


def test_without_room_everything_is_live():
    assert plan([0.5, 0.5], night=0.1, live=2, room=0) == ([], pytest.approx(2))


def test_a_night_that_costs_more_is_not_used():
    assert plan([1.0, 0.9], night=3, live=2, room=5) == ([], pytest.approx(3.8))


def test_nobody_and_nothing_free():
    assert plan([], 1, 1, 3) == ([], 0)
    assert plan([0.0, 0.1], night=0, live=1, room=5) == ([1], 0)


def test_no_other_choice_is_cheaper():
    rng = random.Random(5)
    for _ in range(30):
        chances = [rng.random() for _ in range(7)]
        night, live, room = rng.uniform(0.1, 1), rng.uniform(0.5, 3), rng.randint(0, 7)
        who, cost = plan(chances, night, live, room)
        best = min(
            sum(night if i in c else p * live for i, p in enumerate(chances))
            for n in range(room + 1)
            for c in itertools.combinations(range(7), n)
        )
        assert cost == pytest.approx(best) and len(who) <= room and who == sorted(who)


def test_many_customers_are_planned_quickly():
    n = 60_000
    who, _ = plan([(i % 100) / 100 for i in range(n)], night=0.1, live=1, room=n)
    assert len(who) == n * 89 // 100

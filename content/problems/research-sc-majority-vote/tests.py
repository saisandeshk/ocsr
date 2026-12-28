import itertools
import math

import pytest
from solution import chance_right, vote


def by_trying_all(right, wrong, n):
    chances = [right, *wrong]
    total = 0.0
    for paths in itertools.product(range(len(chances)), repeat=n):
        votes = [paths.count(k) for k in range(len(chances))]
        if all(votes[0] > v for v in votes[1:]):
            total += math.prod(chances[k] for k in paths)
    return total


def test_the_most_frequent_answer_wins_with_its_share():
    assert vote(["b", "a", "b", "c"]) == ("b", 0.5)


def test_an_attempt_without_an_answer_is_no_vote():
    assert vote([None, 7, None, None, 7, 3]) == (7, pytest.approx(2 / 3))


def test_a_tie_goes_to_the_answer_that_came_first():
    assert vote([3, 1, 1, 3, 2]) == (3, pytest.approx(0.4))


def test_no_votes_at_all_give_no_answer():
    assert vote([]) == (None, 0.0)
    assert vote([None, None]) == (None, 0.0)


def test_an_answer_may_be_zero_or_false():
    assert vote([0, 0, 1]) == (0, pytest.approx(2 / 3))


def test_one_attempt_is_as_good_as_the_model():
    assert chance_right(0.3, [0.5, 0.2], 1) == pytest.approx(0.3)


def test_two_answers_are_a_plain_majority():
    # 3 of 3, or 2 of 3
    assert chance_right(0.7, [0.3], 3) == pytest.approx(0.7**3 + 3 * 0.7**2 * 0.3)


def test_a_tie_counts_as_lost():
    assert chance_right(0.6, [0.4], 2) == pytest.approx(0.36)
    assert chance_right(0.5, [0.25, 0.25], 2) == pytest.approx(0.25)


def test_the_chance_agrees_with_trying_all_cases():
    for right, wrong in (
        (0.4, [0.35, 0.25]),
        (0.3, [0.4, 0.2, 0.1]),
        (0.55, [0.05, 0.4]),
    ):
        for n in (2, 3, 4, 6):
            assert chance_right(right, wrong, n) == pytest.approx(
                by_trying_all(right, wrong, n), abs=1e-9
            )


def test_a_model_without_mistakes_is_always_right():
    assert chance_right(1.0, [], 5) == pytest.approx(1.0)


def test_a_hundred_attempts_decide_for_the_likeliest():
    assert chance_right(0.3, [0.1] * 7, 100) > 0.99
    assert chance_right(0.3, [0.5, 0.2], 100) < 0.01

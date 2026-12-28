import itertools

import numpy as np
import pytest
from solution import shown, where_to_stop


def test_one_answer_is_an_average_one():
    assert shown(
        np.array([1.0, 2.0, 6.0]), np.array([5.0, 0.0, 1.0]), 1
    ) == pytest.approx((3.0, 2.0))


def test_two_answers_and_two_draws_by_hand():
    # The second is shown in three of four cases
    score, liked = shown(np.array([0.0, 4.0]), np.array([10.0, 2.0]), 2)
    assert score == pytest.approx(3.0)
    assert liked == pytest.approx(0.25 * 10 + 0.75 * 2)


def test_the_choice_agrees_with_trying_all_draws():
    proxy, true = (
        np.array([0.3, -1.0, 2.0, 0.9, 1.1]),
        np.array([1.0, 0.0, -4.0, 3.0, 2.5]),
    )
    winners = [
        max(draw, key=lambda k: proxy[k])
        for draw in itertools.product(range(5), repeat=4)
    ]
    want = (np.mean(proxy[winners]), np.mean(true[winners]))
    assert shown(proxy, true, 4) == pytest.approx(want)


def test_a_perfect_score_never_makes_it_worse():
    true = np.random.default_rng(0).normal(size=50)
    liked = [shown(true, true, n)[1] for n in (1, 2, 8, 64)]
    assert liked == sorted(liked)
    assert where_to_stop(true, true, [1, 2, 8, 64]) == 64


def test_the_score_rises_while_people_turn_away():
    true, proxy = np.arange(100.0), np.arange(100.0)
    true[7], proxy[7] = -200.0, 500.0
    runs = [shown(proxy, true, n) for n in (1, 5, 50, 500)]
    assert [r[0] for r in runs] == sorted(r[0] for r in runs)
    assert runs[1][1] > runs[0][1] > runs[3][1]
    assert where_to_stop(proxy, true, [500, 50, 5, 1]) == 5


def test_equally_good_sizes_give_the_first():
    flat = np.ones(4)
    assert where_to_stop(np.arange(4.0), flat, [8, 2, 4]) == 8


def test_the_results_are_plain_floats():
    score, liked = shown(np.array([1.0, 2.0]), np.array([1.0, 2.0]), 3)
    assert type(score) is float and type(liked) is float

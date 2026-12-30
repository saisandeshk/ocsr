import math
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
winner, safe_range, closest_flip = mod.winner, mod.safe_range, mod.closest_flip

SCORES = {"p": {"x": 4, "y": 1, "z": 2}, "q": {"x": 2, "y": 4, "z": 2}}


def total(scores, weights, option):
    return sum(weights[c] * scores[option][c] for c in weights)


def test_the_largest_sum_wins():
    assert winner(SCORES, {"x": 2, "y": 1, "z": 9}) == "p"
    assert winner(SCORES, {"x": 1, "y": 1, "z": 9}) == "q"


def test_of_equal_sums_the_first_one():
    assert winner(SCORES, {"x": 3, "y": 2, "z": 1}) == "p"
    assert winner({"q": SCORES["q"], "p": SCORES["p"]}, {"x": 3, "y": 2, "z": 1}) == "q"


def test_the_two_kinds_of_limits():
    weights = {"x": 2, "y": 1, "z": 9}
    # p leads by 2x - 3y.
    assert safe_range(SCORES, weights, "x") == (pytest.approx(1.5), math.inf)
    assert safe_range(SCORES, weights, "y") == (0.0, pytest.approx(4 / 3))
    assert safe_range(SCORES, weights, "z") == (0.0, math.inf)


def test_the_narrowest_opponent_counts():
    scores = SCORES | {"r": {"x": 3, "y": 1, "z": 3}}
    weights = {"x": 5, "y": 1, "z": 2}
    # r limits z at 5 and x at 2, and q limits x at 1.5.
    assert safe_range(scores, weights, "x") == (pytest.approx(2), math.inf)
    assert safe_range(scores, weights, "z") == (0.0, pytest.approx(5))


def test_the_smallest_change_is_relative():
    # x can go from 2 down to 1.5, a quarter. y can go from 1 up to 1.33, a third.
    assert closest_flip(SCORES, {"x": 2, "y": 1, "z": 9}) == ("x", pytest.approx(1.5))
    scores = {"p": {"a": 3, "b": 1}, "q": {"a": 1, "b": 2}}
    assert closest_flip(scores, {"b": 4, "a": 10})[0] == "a"


def test_the_smallest_change_can_be_one_upward():
    # p leads by 3x + 3y - 5z. z can go up to 1.2, x and y down to 2/3.
    scores = {"p": {"x": 3, "y": 3, "z": 0}, "q": {"x": 0, "y": 0, "z": 5}}
    got = closest_flip(scores, {"x": 1, "y": 1, "z": 1})
    assert got == ("z", pytest.approx(1.2))


def test_an_option_that_is_better_everywhere_never_loses():
    scores = {"bad": {"x": 1, "y": 2}, "good": {"x": 3, "y": 2}}
    weights = {"x": 1, "y": 7}
    assert safe_range(scores, weights, "x") == (0.0, math.inf)
    assert closest_flip(scores, weights) is None


def test_random_tables_are_checked_on_both_sides_of_the_limit():
    rng = random.Random(1)
    flips = 0
    for _ in range(150):
        criteria = "abcd"[: rng.randint(2, 4)]
        scores = {o: {c: rng.randint(1, 5) for c in criteria} for o in "pqrs"}
        weights = {c: rng.uniform(1, 9) for c in criteria}
        best = winner(scores, weights)
        for c in criteria:
            low, high = safe_range(scores, weights, c)
            assert 0 <= low <= weights[c] <= high
            tries = [(low + 1e-6, True), (min(high, 1e6) - 1e-6, True)]
            tries += [(low - 1e-6, False)] * (low > 0) + [(high + 1e-6, False)] * (
                high < 1e6
            )
            for weight, stays in tries:
                changed = weights | {c: weight}
                largest = max(total(scores, changed, o) for o in scores)
                assert (total(scores, changed, best) >= largest - 1e-9) == stays
                flips += not stays
    assert flips > 100


def test_nothing_is_changed():
    weights = {"x": 2, "y": 1, "z": 9}
    closest_flip(SCORES, weights)
    assert weights == {"x": 2, "y": 1, "z": 9}

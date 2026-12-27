import math

import pytest
from _load import load_solution

solve = load_solution(__file__).solve

BEAMS = [([7], -1.2), ([5, 2, 9], -2.1), ([5, 2, 8, 1, 4], -2.9)]


def test_with_alpha_0_the_plain_score_decides():
    assert solve(BEAMS, 0.0) == ([7], -1.2)


def test_with_alpha_1_the_mean_of_a_token_decides():
    # Per token: -1.2, -0.7 and -0.58.
    assert solve(BEAMS, 1.0) == ([5, 2, 8, 1, 4], -2.9)


def test_an_alpha_between_them():
    # 3 ** 0.6 = 1.933 and 5 ** 0.6 = 2.627: -1.2, -1.086 and -1.104.
    assert solve(BEAMS, 0.6) == ([5, 2, 9], -2.1)


def test_the_order_of_the_beams_does_not_matter():
    for alpha in (0.0, 0.6, 1.0):
        assert solve(BEAMS[::-1], alpha) == solve(BEAMS, alpha)


def test_ten_good_tokens_beat_two_middling_ones():
    good, middling = (list(range(10)), 10 * math.log(0.8)), ([1, 2], 2 * math.log(0.5))
    assert solve([good, middling], 0.0) == middling
    assert solve([good, middling], 1.0) == good


def test_of_equal_scores_the_smaller_list_wins():
    assert solve([([3, 1], -2.0), ([2, 9], -2.0)], 1.0) == ([2, 9], -2.0)
    assert solve([([2, 9], -2.0), ([3, 1], -2.0)], 1.0) == ([2, 9], -2.0)


def test_a_list_is_smaller_than_one_that_goes_on():
    assert solve([([4, 4], -2.0), ([4], -1.0)], 1.0) == ([4], -1.0)
    assert solve([([4], -1.0), ([4, 4], -2.0)], 1.0) == ([4], -1.0)


def test_a_text_without_tokens_has_the_length_1():
    assert solve([([], -3.0), ([1, 2], -5.0)], 1.0) == ([1, 2], -5.0)
    assert solve([([], -3.0), ([1, 2], -7.0)], 1.0) == ([], -3.0)


def test_the_same_score_with_no_sum_of_logarithms():
    # Scores need not be negative: a certain text has 0.
    assert solve([([1, 2, 3], 0.0), ([1], -0.1)], 0.5) == ([1, 2, 3], 0.0)


def test_what_cannot_be_answered_is_an_error():
    with pytest.raises(ValueError):
        solve([], 1.0)
    with pytest.raises(ValueError):
        solve(BEAMS, -0.5)

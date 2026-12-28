import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
disagreement, q_statistic, majority_right = (
    mod.disagreement,
    mod.q_statistic,
    mod.majority_right,
)


import numpy as np
import pytest


def table(*rows):
    return np.array([[c == "1" for c in row] for row in rows])


def test_two_models_counted_by_hand():
    # Both right 3, both wrong 2, only the first 2, only the second 1.
    correct = table("11100110", "11100001")
    assert np.allclose(disagreement(correct), [[0, 3 / 8], [3 / 8, 0]])
    assert np.allclose(q_statistic(correct), [[1, 4 / 8], [4 / 8, 1]])


def test_all_pairs_agree_with_loops():
    correct = np.random.default_rng(0).random((5, 60)) < 0.7
    d, q = disagreement(correct), q_statistic(correct)
    assert d.shape == q.shape == (5, 5)
    for i in range(5):
        for j in range(5):
            pairs = list(zip(correct[i].tolist(), correct[j].tolist()))
            n11, n00, n10, n01 = (
                pairs.count(p)
                for p in ((True, True), (False, False), (True, False), (False, True))
            )
            assert d[i, j] == pytest.approx((n10 + n01) / 60)
            assert q[i, j] == pytest.approx(
                (n11 * n00 - n10 * n01) / (n11 * n00 + n10 * n01)
            )


def test_opposite_models_have_minus_one():
    assert np.allclose(q_statistic(table("1100", "0011")), [[1, -1], [-1, 1]])


def test_independent_mistakes_give_zero():
    # Every combination comes up as often as independence demands: 4, 2, 2, 1 of nine.
    assert q_statistic(table("111111000", "111100110"))[0, 1] == pytest.approx(0)


def test_where_nothing_can_be_said_stands_nan():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = q_statistic(table("1111", "1100"))
    assert np.isnan(got[0]).all() and np.isnan(got[1, 0]) and got[1, 1] == 1


def test_the_majority_needs_more_than_half():
    correct = table("1110", "1100", "1000", "1010")
    assert majority_right(correct) == 0.25 and majority_right(correct[:3]) == 0.5
    assert type(majority_right(correct)) is float


def test_the_same_quality_gives_good_and_bad_teams():
    lucky = table("1111110000", "1110001110", "0001111110")
    unlucky = table("1111110000", "1111001100", "1111000011")
    assert (lucky.mean(axis=1) == 0.6).all() and (unlucky.mean(axis=1) == 0.6).all()
    assert majority_right(lucky) == 0.9 and majority_right(unlucky) == 0.4
    assert q_statistic(lucky)[0, 1] < 0 < q_statistic(unlucky)[0, 1]


def test_large_counts_do_not_overflow():
    correct = np.random.default_rng(1).random((2, 100_000)) < 0.5
    small = correct.astype(np.int8)
    assert abs(q_statistic(correct)[0, 1]) < 0.05 and np.allclose(
        q_statistic(small == 1), q_statistic(correct)
    )


def test_the_table_stays_as_it_is():
    correct = table("10", "01")
    disagreement(correct)
    q_statistic(correct)
    majority_right(correct)
    assert correct.tolist() == [[True, False], [False, True]]

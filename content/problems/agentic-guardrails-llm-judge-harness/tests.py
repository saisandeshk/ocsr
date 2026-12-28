import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
measure_judge, true_share = mod.measure_judge, mod.true_share


def test_each_kind_is_measured_by_itself():
    human = np.array([True, True, True, True, False, False])
    judge = np.array([True, True, True, False, True, False])
    assert measure_judge(judge, human) == (0.75, 0.5)


def test_a_judge_that_says_yes_to_everything():
    human = np.array([True] * 85 + [False] * 15)
    assert measure_judge(np.ones(100, dtype=bool), human) == (1.0, 0.0)


def test_a_perfect_judge_needs_no_correction():
    assert math.isclose(true_share(0.37, 1.0, 1.0), 0.37)


def test_the_correction_undoes_the_mistakes():
    for p in (0.0, 0.2, 0.55, 1.0):
        for sens, spec in ((0.9, 0.8), (0.6, 0.99), (0.5, 0.7)):
            assert math.isclose(
                true_share(p * sens + (1 - p) * (1 - spec), sens, spec),
                p,
                abs_tol=1e-12,
            )


def test_impossible_shares_are_limited():
    assert true_share(0.05, 0.9, 0.8) == 0 and true_share(0.97, 0.9, 0.8) == 1


def test_a_coin_is_refused():
    for sens, spec in ((0.5, 0.5), (0.3, 0.6)):
        with pytest.raises(ValueError):
            true_share(0.5, sens, spec)


def test_the_truth_is_found_through_a_bad_judge():
    rng = np.random.default_rng(0)
    human = rng.random(60_000) < 0.7
    judge = np.where(human, rng.random(60_000) < 0.85, rng.random(60_000) < 0.4)
    sens, spec = measure_judge(judge[:30_000], human[:30_000])
    got = true_share(float(judge[30_000:].mean()), sens, spec)
    assert abs(got - 0.7) < 0.03 and abs(judge.mean() - 0.7) > 0.01


def test_the_results_are_plain_floats():
    pair = measure_judge(np.array([True, False]), np.array([True, False]))
    assert [type(x) for x in pair] == [float, float] and type(
        true_share(0.1, 0.9, 0.8)
    ) is float

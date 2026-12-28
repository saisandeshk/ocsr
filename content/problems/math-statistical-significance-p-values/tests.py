import numpy as np

from _load import load_solution

mod = load_solution(__file__)
bonferroni, holm = mod.bonferroni, mod.holm


def test_one_test_needs_no_correction():
    for f in (bonferroni, holm):
        assert f(np.array([0.04])).tolist() == [True]
        assert f(np.array([0.06])).tolist() == [False]


def test_the_limit_is_divided_by_the_number_of_tests():
    assert bonferroni(np.array([0.012, 0.03, 0.0125, 0.013])).tolist() == [
        True,
        False,
        True,
        False,
    ]


def test_holm_becomes_milder_from_step_to_step():
    p = np.array([0.012, 0.016, 0.024, 0.049])
    assert holm(p).tolist() == [True] * 4 and bonferroni(p).tolist() == [
        True,
        False,
        False,
        False,
    ]


def test_the_answer_stands_in_the_order_of_the_input():
    assert holm(np.array([0.9, 0.001, 0.5, 0.012])).tolist() == [
        False,
        True,
        False,
        True,
    ]


def test_after_the_first_miss_it_is_over():
    # Limits 0.0125, 0.0167, 0.025, 0.05: the second misses,
    # the third and the fourth would pass.
    assert holm(np.array([0.04, 0.024, 0.02, 0.001])).tolist() == [
        False,
        False,
        False,
        True,
    ]


def test_a_value_on_the_limit_counts():
    assert holm(np.array([0.25, 0.5]), alpha=0.5).tolist() == [True, True]
    assert bonferroni(np.array([0.25, 0.5]), alpha=0.5).tolist() == [True, False]


def test_holm_finds_all_that_bonferroni_finds():
    rng = np.random.default_rng(0)
    for _ in range(300):
        p = rng.random(rng.integers(1, 12)) ** 4
        assert np.all(holm(p) >= bonferroni(p))


def test_false_hits_stay_rare_among_many_tests():
    rng = np.random.default_rng(1)
    p = rng.random((3000, 20))
    p[:, :5] /= 1e4
    for f in (bonferroni, holm):
        assert np.mean([f(row)[5:].any() for row in p]) < 0.065
    assert np.mean([(row[5:] <= 0.05).any() for row in p]) > 0.5


def test_nothing_in_and_nothing_out():
    for f in (bonferroni, holm):
        got = f(np.array([]))
        assert got.shape == (0,) and got.dtype == bool


def test_the_input_is_not_changed():
    p = np.array([0.3, 0.001, 0.02])
    holm(p)
    assert p.tolist() == [0.3, 0.001, 0.02]

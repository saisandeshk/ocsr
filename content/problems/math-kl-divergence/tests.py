import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
kl_divergence = _module.kl_divergence
closest = _module.closest


def test_a_small_case_by_hand():
    # 0.5 * log2(0.5 / 0.25) twice for the first two, and nothing for the last two.
    p, q = np.array([0.5, 0.5, 0.0, 0.0]), np.full(4, 0.25)
    got = kl_divergence(p, q)
    assert np.isclose(got, 1) and isinstance(got, float)


def test_agrees_with_the_sum_of_ratios():
    rng = np.random.default_rng(0)
    for K in (2, 5, 40):
        p, q = rng.dirichlet(np.ones(K), size=2)
        assert np.isclose(kl_divergence(p, q), np.sum(p * np.log2(p / q))), K
        assert np.isclose(kl_divergence(p, q, base=np.e), np.sum(p * np.log(p / q))), K


def test_the_two_directions_differ():
    p, q = np.array([0.9, 0.1]), np.array([0.5, 0.5])
    assert np.isclose(kl_divergence(p, q), 0.9 * math.log2(1.8) + 0.1 * math.log2(0.2))
    assert np.isclose(kl_divergence(q, p), 0.5 * math.log2(5 / 9) + 0.5 * math.log2(5))


def test_never_negative_and_zero_for_the_same():
    rng = np.random.default_rng(1)
    for p in rng.dirichlet(np.ones(7), size=100):
        nearly = p * (1 + 1e-15 * rng.normal(size=7))
        assert (
            0 <= kl_divergence(p, p.copy()) < 1e-12
            and 0 <= kl_divergence(p, nearly) < 1e-12
        )


def test_what_one_side_calls_impossible():
    p, q = np.array([0.5, 0.5]), np.array([1.0, 0.0])
    assert kl_divergence(p, q) == math.inf and np.isclose(kl_divergence(q, p), 1)


def test_forward_covers_both_hills_and_reverse_sits_on_one():
    p = np.array([0.30, 0.18, 0.02, 0.00001, 0.01999, 0.18, 0.30])
    wide = np.full(7, 1 / 7)
    right = np.array([0.001, 0.001, 0.001, 0.007, 0.08, 0.36, 0.55])
    candidates = np.stack([right, wide])
    assert closest(p, candidates) == 1 and closest(p, candidates, reverse=True) == 0


def test_the_first_of_equally_close_ones():
    p = np.array([0.5, 0.5])
    candidates = np.array([[1.0, 0.0], [0.75, 0.25], [0.25, 0.75], [0.75, 0.25]])
    assert closest(p, candidates) == 1 and isinstance(closest(p, candidates), int)


def test_nothing_is_changed():
    p, candidates = np.array([0.0, 1.0]), np.array([[0.5, 0.5], [0.1, 0.9]])
    assert closest(p, candidates) == 1
    assert p.tolist() == [0, 1] and candidates.tolist() == [[0.5, 0.5], [0.1, 0.9]]

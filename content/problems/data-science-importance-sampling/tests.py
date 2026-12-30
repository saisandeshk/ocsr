import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
importance_mean = _module.importance_mean
effective_number = _module.effective_number


def log_normal(x, mean, sd):
    return -((x - mean) ** 2) / (2 * sd**2) - np.log(sd * np.sqrt(2 * np.pi))


def test_three_points_by_hand():
    # The weights are 2, 1 and 1/2, so the weighted values are 6, 0 and 3.
    p, q = np.array([0.4, 0.2, 0.1]), np.array([0.2, 0.2, 0.2])
    m, off = importance_mean(np.array([3.0, 0.0, 6.0]), np.log(p), np.log(q))
    assert np.isclose(m, 3) and np.isclose(off, 3 / math.sqrt(3))
    assert isinstance(m, float) and isinstance(off, float)


def test_the_same_world_is_a_plain_mean():
    values, log_p = np.array([1.0, 2.0, 6.0]), np.array([-1.0, -5.0, -2.0])
    m, off = importance_mean(values, log_p, log_p)
    assert np.isclose(m, 3) and np.isclose(off, np.std(values, ddof=1) / math.sqrt(3))
    assert np.isclose(effective_number(log_p, log_p), 3)


def test_a_rare_event_is_found():
    x = np.random.default_rng(0).normal(6, 1, size=20_000)
    m, off = importance_mean(x > 6, log_normal(x, 0, 1), log_normal(x, 6, 1))
    want = math.erfc(6 / math.sqrt(2)) / 2
    assert abs(m - want) < 4 * off and off < 0.02 * want


def test_a_mean_from_a_wider_world():
    x = np.random.default_rng(1).normal(0, 3, size=50_000)
    log_p, log_q = log_normal(x, 1, 1), log_normal(x, 0, 3)
    assert abs(importance_mean(x, log_p, log_q)[0] - 1) < 0.05
    assert abs(importance_mean(x**2, log_p, log_q)[0] - 2) < 0.1


def test_the_effective_number_by_hand():
    # Weights 1, 1 and 2: 16 / 6.
    got = effective_number(np.log([1.0, 1.0, 2.0]), np.zeros(3))
    assert np.isclose(got, 16 / 6) and isinstance(got, float)
    assert np.isclose(effective_number(np.array([0.0, -80.0, -90.0]), np.zeros(3)), 1)


def test_a_huge_constant_changes_nothing():
    log_p, log_q = np.array([0.0, 1.0, 0.5]), np.array([0.3, 0.2, 0.1])
    want = effective_number(log_p, log_q)
    for c in (1000, -1000):
        assert np.isclose(effective_number(log_p + c, log_q), want), c
        assert np.isclose(effective_number(log_p, log_q + c), want), c


def test_weights_that_are_worlds_apart():
    # Next to a weight of 1, one of e^-1000 counts for nothing.
    zeros = np.zeros(3)
    assert np.isclose(effective_number(np.array([0.0, 1000.0, 0.0]), zeros), 1)
    assert np.isclose(effective_number(np.array([0.0, -1000.0, 0.0]), zeros), 2)


def test_nothing_is_changed():
    values, log_p, log_q = (
        np.array([True, False]),
        np.array([0.0, -1.0]),
        np.array([-1.0, 0.0]),
    )
    importance_mean(values, log_p, log_q)
    effective_number(log_p, log_q)
    assert (
        values.tolist() == [True, False]
        and log_p.tolist() == [0, -1]
        and log_q.tolist() == [-1, 0]
    )

import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
critical_batch, steps_needed = mod.critical_batch, mod.steps_needed


def test_two_rows_by_hand():
    # Variances 2 and 0, mean (3, 1): 2 / (10 - 2 / 2).
    assert math.isclose(critical_batch(np.array([[2.0, 1.0], [4.0, 1.0]])), 2 / 9)


def test_rows_that_agree_need_no_company():
    assert critical_batch(np.tile([1.0, -2.0], (5, 1))) == 0
    assert critical_batch(np.zeros((3, 2))) == 0


def test_a_signal_below_the_noise_is_infinite():
    assert critical_batch(np.array([[1.0, 0.0], [-1.0, 0.0]])) == math.inf
    assert critical_batch(np.array([[2.0], [0.0]])) == math.inf


def test_the_unit_of_the_gradients_does_not_matter():
    g = 0.3 + np.random.default_rng(0).normal(size=(50, 20))
    assert math.isclose(critical_batch(g), critical_batch(1000 * g), rel_tol=1e-9)


def test_the_true_value_is_found():
    rng = np.random.default_rng(1)
    g = 0.1 + rng.normal(0, 2, size=(20_000, 50))
    assert abs(critical_batch(g) / 400 - 1) < 0.15


def test_few_rows_in_many_dimensions_are_corrected():
    rng = np.random.default_rng(2)
    noise = signal = 0.0
    got = []
    for _ in range(20):
        g = 0.05 + rng.normal(size=(100, 2000))
        got.append(critical_batch(g))
        noise += g.var(axis=0, ddof=1).sum()
        signal += np.sum(g.mean(axis=0) ** 2)
    assert abs(np.median(got) / 400 - 1) < 0.15 and noise / signal < 120


def test_the_result_is_a_plain_float():
    g = 1 + np.random.default_rng(3).normal(size=(10, 4))
    before = g.copy()
    assert type(critical_batch(g)) is float and np.array_equal(g, before)


def test_the_steps_for_small_and_large_batches():
    assert steps_needed(100, 100, 500) == 1000
    assert steps_needed(200, 100, 500) == 750
    assert math.isclose(
        steps_needed(1, 1000, 10) / steps_needed(2, 1000, 10), 2, rel_tol=2e-3
    )
    assert math.isclose(steps_needed(1e9, 1000, 10), 10, rel_tol=1e-5)

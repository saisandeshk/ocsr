import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
fit, predict = mod.fit, mod.predict
N = np.array([1e5, 1e6, 1e7, 1e8, 1e9])


def test_the_law_by_hand():
    assert math.isclose(predict(16.0, (8.0, 0.5, 1.0)), 3)


def test_two_points_give_the_exact_line():
    law = fit(np.array([1.0, 100.0]), np.array([10.0, 1.0]), np.zeros(1))
    assert np.allclose(law, (10, 0.5, 0)) and all(type(v) is float for v in law)


def test_an_exact_law_is_found_again():
    for a, b, c in ((50.0, 0.3, 1.5), (3.0, 0.1, 0.4)):
        assert np.allclose(fit(N, c + a * N**-b, np.arange(0, 2, 0.1)), (a, b, c))


def test_floors_above_a_loss_are_skipped():
    loss = 1.0 + 9 * N**-0.2
    law = fit(N, loss, np.array([5.0, loss.min(), 1.0, 0.5]))
    assert np.isclose(law[2], 1.0)


def test_the_error_of_the_loss_decides():
    rng = np.random.default_rng(0)
    loss = 1.2 + 20 * N**-0.22 + rng.normal(0, 0.02, 5)
    floors = np.linspace(0, 1.3, 27)
    a, b, c = fit(N, loss, floors)
    errors = []
    for f in floors:
        if f < loss.min():
            slope, start = np.polyfit(np.log(N), np.log(loss - f), 1)
            errors.append((np.mean((f + np.exp(start) * N**slope - loss) ** 2), f))
    assert np.isclose(c, min(errors)[1])


def test_a_law_without_its_floor_is_too_hopeful():
    loss = 1.7 + 60 * N**-0.25
    truth = 1.7 + 60 * 1e11**-0.25
    with_floor, without = (
        predict(1e11, fit(N, loss, f)) for f in (np.linspace(0, 1.7, 18), np.zeros(1))
    )
    assert abs(with_floor - truth) < 0.01 and without < truth - 0.2


def test_nothing_that_was_passed_in_is_changed():
    n, loss = N.copy(), 1.0 + 9 * N**-0.2
    before = loss.copy()
    fit(n, loss, np.array([0.0, 0.9]))
    assert np.array_equal(n, N) and np.array_equal(loss, before)

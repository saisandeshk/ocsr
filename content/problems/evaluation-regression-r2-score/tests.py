import numpy as np
import pytest
from _load import load_solution

r2_score = load_solution(__file__).r2_score

Y = np.array([1.0, 2.0, 3.0, 4.0])


def test_every_prediction_is_right():
    assert r2_score(Y, Y) == 1.0


def test_always_the_mean_gets_0():
    assert np.isclose(r2_score(Y, np.full(4, 2.5)), 0.0)


def test_the_squares_by_hand():
    # Errors 1, 0, 0, 1 against 2.25, 0.25, 0.25, 2.25.
    assert np.isclose(r2_score(Y, np.array([2.0, 2.0, 3.0, 5.0])), 1 - 2 / 5)


def test_worse_than_the_mean_is_below_0():
    assert np.isclose(r2_score(Y, Y[::-1]), -3.0)


def test_the_truth_comes_first():
    a, b = np.array([0.0, 10.0]), np.array([4.0, 6.0])
    assert np.isclose(r2_score(a, b), 1 - 32 / 50) and np.isclose(
        r2_score(b, a), 1 - 32 / 2
    )


def test_the_unit_does_not_matter():
    p = np.array([1.2, 1.7, 3.3, 3.6])
    assert np.isclose(r2_score(Y, p), r2_score(1000 * Y + 7, 1000 * p + 7))


def test_the_same_errors_on_targets_that_vary_less():
    errors = np.array([0.1, -0.1, 0.1, -0.1])
    assert r2_score(Y, Y + errors) > 0.98 and r2_score(Y / 10, Y / 10 + errors) < 0.3


def test_equal_targets_are_an_error():
    for value in (5.0, 0.1):
        with pytest.raises(ValueError):
            r2_score(np.full(3, value), np.array([1.0, 2.0, 3.0]))


def test_shapes_that_differ_are_an_error():
    with pytest.raises(ValueError):
        r2_score(Y, Y[:, None])
    with pytest.raises(ValueError):
        r2_score(Y, Y[:3])


def test_the_result_is_a_float_and_nothing_is_changed():
    y, p = Y.copy(), Y + 1
    assert type(r2_score(y, p)) is float
    assert np.array_equal(y, Y) and np.array_equal(p, Y + 1)

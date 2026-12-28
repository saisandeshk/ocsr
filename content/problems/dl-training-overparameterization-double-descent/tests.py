import numpy as np
import pytest
from solution import curve, errors, worst_width


def make_data(rng, n=12, d=4):
    rule = rng.normal(size=d)
    X, X_new = rng.normal(size=(n, d)), rng.normal(size=(200, d))
    return X, X @ rule + 0.5 * rng.normal(size=n), X_new, X_new @ rule


def test_one_hidden_number_by_hand():
    # The hidden layer is 1, 2 and 0. The best factor is (1 * 3 + 2 * 1) / 5 = 1.
    X, y = np.array([[1.0], [2.0], [-3.0]]), np.array([3.0, 1.0, 1.0])
    seen, new = errors(
        np.array([[1.0]]), X, y, np.array([[4.0], [-1.0]]), np.array([5.0, 2.0])
    )
    assert seen == pytest.approx((4 + 1 + 1) / 3)
    assert new == pytest.approx((1 + 4) / 2)


def test_enough_weights_fit_every_example():
    rng = np.random.default_rng(0)
    X, y, X_new, y_new = make_data(rng)
    seen, new = errors(rng.normal(size=(4, 60)), X, y, X_new, y_new)
    assert seen < 1e-18 and new > 0.01


def test_among_many_fits_the_shortest_is_taken():
    # Two equal hidden numbers: the weight is shared
    X, W = np.array([[1.0]]), np.array([[1.0, 1.0]])
    seen, new = errors(W, X, np.array([4.0]), np.array([[2.0]]), np.array([8.0]))
    assert seen == pytest.approx(0.0, abs=1e-20) and new == pytest.approx(
        0.0, abs=1e-20
    )


def test_the_curve_is_the_median_over_the_trials():
    result = curve([3, 9], trials=5, make_data=make_data, d=4)
    assert result.shape == (2, 2)
    want = []
    for trial in range(5):
        rng = np.random.default_rng(trial)
        data = make_data(rng)
        want.append(errors(rng.normal(size=(4, 9)) / 2, *data))
    np.testing.assert_allclose(result[1], np.median(want, axis=0))


def test_the_error_on_seen_examples_only_falls():
    seen = curve([2, 6, 11, 30], 15, make_data, 4)[:, 0]
    assert (np.diff(seen) <= 1e-12).all()


def test_the_worst_width_is_the_number_of_examples():
    widths = [4, 8, 12, 20, 150]
    result = curve(widths, 25, make_data, 4)
    assert worst_width(widths, result) == 12
    assert result[-1, 1] < result[2, 1] / 5


def test_equally_bad_widths_give_the_first():
    assert worst_width([7, 8, 9], np.array([[0.0, 1.0], [0.0, 5.0], [0.0, 5.0]])) == 8

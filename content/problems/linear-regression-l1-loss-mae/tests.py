import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
l1_loss, l1_line = mod.l1_loss, mod.l1_line
X = np.arange(8.0)
LINE = 2 * X + 1


def loss_of(line, x, y):
    return np.mean([abs(line[0] * a + line[1] - b) for a, b in zip(x, y)])


def test_the_loss_of_three_predictions():
    got = l1_loss(np.array([1.0, 5.0, 2.0]), np.array([2.0, 2.0, 2.0]))
    assert got == pytest.approx(4 / 3) and type(got) is float


def test_the_loss_of_a_table_is_one_number():
    a, b = np.zeros((2, 3)), np.array([[1.0, -1.0, 2.0], [0.0, 0.0, -8.0]])
    assert l1_loss(a, b) == 2.0


def test_points_on_a_line_give_this_line():
    got = l1_line(X, LINE)
    assert got == pytest.approx((2.0, 1.0)) and [type(v) for v in got] == [float, float]


def test_two_points_are_enough():
    assert l1_line(np.array([3.0, 1.0]), np.array([0.0, 8.0])) == pytest.approx(
        (-4.0, 12.0)
    )


def test_a_wrong_target_does_not_move_the_line():
    for at in (0, 3, 7):
        for wrong in (150.0, -9999.0):
            y = LINE.copy()
            y[at] = wrong
            assert l1_line(X, y) == pytest.approx((2.0, 1.0))


def test_three_wrong_rows_of_eight_do_not_move_it_either():
    y = LINE.copy()
    y[[1, 4, 6]] = [500.0, -80.0, 1e6]
    assert l1_line(X, y) == pytest.approx((2.0, 1.0))


def test_rows_with_the_same_x_are_no_problem():
    x = np.array([0.0, 0.0, 0.0, 4.0, 4.0, 4.0])
    y = np.array([1.0, 2.0, 50.0, 6.0, 7.0, 8.0])
    # The medians are 2 on the left and 7 on the right.
    assert l1_line(x, y) == pytest.approx((1.25, 2.0))


def test_no_other_line_is_better():
    rng = np.random.default_rng(0)
    for _ in range(5):
        x, y = rng.normal(size=15), rng.normal(size=15)
        got = l1_line(x, y)
        least = loss_of(got, x, y)
        others = np.concatenate(
            [
                rng.normal(size=(3000, 2)),
                np.array(got) + 0.05 * rng.normal(size=(3000, 2)),
            ]
        )
        losses = np.abs(others[:, :1] * x + others[:, 1:] - y).mean(axis=1)
        assert losses.min() >= least - 1e-12


def test_it_agrees_with_scikit_learn():
    linear_model = pytest.importorskip("sklearn.linear_model")
    rng = np.random.default_rng(1)
    x = rng.uniform(0, 10, size=31)
    y = 3 * x - 2 + rng.standard_cauchy(size=31)
    model = linear_model.QuantileRegressor(quantile=0.5, alpha=0).fit(x[:, None], y)
    assert loss_of(l1_line(x, y), x, y) == pytest.approx(
        loss_of((model.coef_[0], model.intercept_), x, y)
    )


def test_the_data_stay_as_they_are():
    x, y = X.copy(), LINE.copy()
    l1_line(x, y)
    assert np.array_equal(x, X) and np.array_equal(y, LINE)

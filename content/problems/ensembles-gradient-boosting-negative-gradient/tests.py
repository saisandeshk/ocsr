import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
negative_gradient = _module.negative_gradient
fit_tree_to_negative_gradient = _module.fit_tree_to_negative_gradient
predict_regression_tree = load_solution(
    "decision-trees-regression-trees"
).predict_regression_tree


def losses(y, f, loss):
    """The loss of each row, as it stands in the table."""
    if loss == "squared":
        return (y - f) ** 2 / 2
    if loss == "absolute":
        return np.abs(y - f)
    p = 1 / (1 + np.exp(-f))
    return -y * np.log(p) - (1 - y) * np.log(1 - p)


def test_the_squared_error_gives_the_residual():
    got = negative_gradient(np.array([3.0, -1.0, 2.0]), np.array([1.0, -1.0, 5.0]))
    assert np.allclose(got, [2.0, 0.0, -3.0])


def test_the_absolute_error_gives_only_the_direction():
    got = negative_gradient(
        np.array([3.0, -1.0, 500.0, 2.0]), np.array([1.0, -1.0, 0.0, 9.0]), "absolute"
    )
    assert np.allclose(got, [1.0, 0.0, 1.0, -1.0])


def test_the_logistic_loss_compares_with_the_probability():
    # At a score of 0 the probability is one half.
    got = negative_gradient(np.array([1, 0]), np.array([0.0, 0.0]), "logistic")
    assert np.allclose(got, [0.5, -0.5])


def test_all_three_agree_with_a_small_step():
    rng = np.random.default_rng(0)
    f = rng.normal(size=20) * 2
    for loss in ("squared", "absolute", "logistic"):
        y = (
            rng.integers(0, 2, size=20)
            if loss == "logistic"
            else rng.normal(size=20) * 2
        )
        slope = (losses(y, f + 1e-6, loss) - losses(y, f - 1e-6, loss)) / 2e-6
        assert np.allclose(negative_gradient(y, f, loss), -slope, atol=1e-5), loss


def test_a_step_in_this_direction_lowers_every_loss():
    y, f = np.array([1.0, 0.0, 1.0]), np.array([-0.4, 0.3, 0.2])
    for loss in ("squared", "absolute", "logistic"):
        assert (
            losses(y, f + 0.01 * negative_gradient(y, f, loss), loss)
            < losses(y, f, loss)
        ).all()


def test_an_unknown_loss_is_an_error():
    with pytest.raises(ValueError):
        negative_gradient(np.array([1.0]), np.array([1.0]), "cubic")


def test_the_tree_learns_what_is_missing_and_not_the_target():
    X, y = np.array([[1.0], [2.0], [3.0], [4.0]]), np.array([10.0, 10.0, 20.0, 20.0])
    tree = fit_tree_to_negative_gradient(
        X, y, np.array([9.0, 9.0, 25.0, 25.0]), max_depth=1
    )
    assert np.allclose(predict_regression_tree(tree, X), [1.0, 1.0, -5.0, -5.0])


def test_the_tree_uses_the_loss_that_was_asked_for():
    X, y = np.array([[1.0], [2.0], [3.0]]), np.array([7.0, 0.0, 900.0])
    tree = fit_tree_to_negative_gradient(
        X, y, np.zeros(3), max_depth=3, loss="absolute"
    )
    assert np.allclose(predict_regression_tree(tree, X), [1.0, 0.0, 1.0])


def test_the_predictions_are_left_as_they_were():
    y, f = np.array([1.0, 2.0]), np.array([0.5, 0.5])
    negative_gradient(y, f)
    fit_tree_to_negative_gradient(np.array([[0.0], [1.0]]), y, f, max_depth=1)
    assert np.array_equal(y, [1.0, 2.0]) and np.array_equal(f, [0.5, 0.5])

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
variance = _module.variance
variance_reduction = _module.variance_reduction
find_best_regression_split = _module.find_best_regression_split
build_regression_tree = _module.build_regression_tree
predict_regression_tree = _module.predict_regression_tree


def test_the_variance_of_three_numbers():
    # The mean is 3, the squared distances 4, 1 and 9.
    assert np.isclose(variance(np.array([1.0, 2.0, 6.0])), 14 / 3)


def test_equal_numbers_and_no_numbers_have_none():
    with np.errstate(all="raise"):
        assert variance(np.array([5.0, 5.0, 5.0])) == 0.0
        assert variance(np.array([])) == 0.0


def test_the_larger_group_counts_more():
    y = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 6.0, 0.0, 10.0])
    # The left six have the variance 5, the right two 25.
    assert np.isclose(
        variance_reduction(y, y[:6], y[6:]), np.var(y) - (6 / 8 * 5 + 2 / 8 * 25)
    )


def test_the_place_of_a_step():
    X, y = np.array([[4.0], [1.0], [3.0], [2.0]]), np.array([12.0, 1.0, 10.0, 3.0])
    feature, threshold, reduction = find_best_regression_split(X, y)
    assert (feature, threshold) == (0, 2.5) and np.isclose(reduction, 20.25)


def test_the_feature_that_says_more_is_taken():
    X = np.array([[1.0, 8.0], [2.0, 3.0], [3.0, 9.0], [4.0, 2.0]])
    assert find_best_regression_split(X, np.array([7.0, 1.0, 7.5, 1.5]))[:2] == (1, 5.5)


def test_of_equal_reductions_the_lowest_threshold():
    X, y = np.array([[1.0], [2.0], [3.0]]), np.array([0.1, 0.7, 0.1])
    assert find_best_regression_split(X, y)[:2] == (0, 1.5)


def test_no_question_reduces_the_variance():
    X = np.array([[1.0], [2.0], [3.0]])
    assert find_best_regression_split(X, np.array([0.1, 0.1, 0.1])) is None
    assert (
        find_best_regression_split(np.ones((3, 2)), np.array([1.0, 2.0, 3.0])) is None
    )


def test_a_leaf_predicts_the_mean():
    leaf = build_regression_tree(
        np.array([[1.0], [2.0], [3.0]]), np.array([2.0, 4.0, 9.0]), max_depth=0
    )
    assert leaf["leaf"] is True and np.isclose(leaf["prediction"], 5.0)


def test_the_same_row_with_two_numbers_ends_in_a_leaf():
    X = np.array([[1.0], [1.0], [2.0]])
    tree = build_regression_tree(X, np.array([3.0, 5.0, 9.0]), max_depth=40)
    assert np.allclose(predict_regression_tree(tree, X), [4.0, 4.0, 9.0])


def test_whole_numbers_give_means_that_are_not():
    X = np.array([[1], [2], [3], [4]])
    tree = build_regression_tree(X, np.array([1, 2, 10, 11]), max_depth=1)
    assert np.allclose(predict_regression_tree(tree, X), [1.5, 1.5, 10.5, 10.5])


def test_beyond_the_last_row_nothing_changes():
    X = np.arange(10.0)[:, None]
    tree = build_regression_tree(X, 2 * X[:, 0], max_depth=3)
    near, far = predict_regression_tree(tree, np.array([[9.0], [900.0]]))
    assert near == far


def test_it_agrees_with_scikit_learn():
    # DecisionTreeRegressor(max_depth=3, random_state=0) has this mean squared error
    # on the same rows.
    rng = np.random.default_rng(4)
    X = rng.normal(size=(60, 2)).round(3)
    y = 2 * X[:, 0] - X[:, 1] ** 2 + rng.normal(scale=0.2, size=60)
    tree = build_regression_tree(X, y, max_depth=3)
    assert np.isclose(
        np.mean((predict_regression_tree(tree, X) - y) ** 2), 0.8723901975
    )

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
train_gradient_boosting = _module.train_gradient_boosting
predict_gradient_boosting = _module.predict_gradient_boosting

X = np.arange(4.0)[:, None]
Y = np.array([0.0, 0.0, 8.0, 12.0])


def leaf(number):
    return {"leaf": True, "prediction": number}


def test_it_begins_with_the_mean():
    start, trees = train_gradient_boosting(
        X, Y, n_trees=0, max_depth=2, learning_rate=0.1
    )
    assert type(start) is float and start == 5.0 and trees == []
    assert np.allclose(
        predict_gradient_boosting(start, trees, 0.1, X[:3]), [5.0, 5.0, 5.0]
    )


def test_the_first_tree_learns_the_distance_from_the_mean():
    _, (tree,) = train_gradient_boosting(
        X, Y, n_trees=1, max_depth=1, learning_rate=0.1
    )
    assert tree["threshold"] == 1.5
    assert np.isclose(tree["left"]["prediction"], -5.0) and np.isclose(
        tree["right"]["prediction"], 5.0
    )


def test_the_second_tree_learns_what_the_first_has_left():
    # After half of the first tree: 2.5, 2.5, 7.5, 7.5.
    # What is missing: -2.5, -2.5, 0.5, 4.5.
    _, (_, tree) = train_gradient_boosting(
        X, Y, n_trees=2, max_depth=1, learning_rate=0.5
    )
    assert tree["threshold"] == 2.5
    assert np.isclose(tree["left"]["prediction"], -1.5) and np.isclose(
        tree["right"]["prediction"], 4.5
    )


def test_a_prediction_is_the_sum_of_all_parts():
    got = predict_gradient_boosting(
        10.0, [leaf(4.0), leaf(-2.0), leaf(1.0)], 0.5, np.zeros((2, 1))
    )
    assert np.allclose(got, [11.5, 11.5])


def test_new_rows_go_down_the_same_trees():
    start, trees = train_gradient_boosting(
        X, Y, n_trees=30, max_depth=2, learning_rate=0.5
    )
    got = predict_gradient_boosting(
        start, trees, 0.5, np.array([[-9.0], [0.4], [2.2], [77.0]])
    )
    assert np.allclose(got, [0.0, 0.0, 8.0, 12.0], atol=1e-3)


def test_a_perfect_tree_leaves_the_rest_that_the_rate_leaves():
    # Four leaves are enough for four rows, so each round takes away a tenth
    # of what is missing.
    start, trees = train_gradient_boosting(
        X, Y, n_trees=22, max_depth=2, learning_rate=0.1
    )
    left = Y - predict_gradient_boosting(start, trees, 0.1, X)
    assert np.allclose(left, (Y - 5.0) * 0.9**22)


def test_a_learning_rate_of_0_changes_nothing():
    start, trees = train_gradient_boosting(
        X, Y, n_trees=3, max_depth=1, learning_rate=0.0
    )
    assert np.allclose(predict_gradient_boosting(start, trees, 0.0, X), 5.0)


def test_more_trees_come_closer_to_the_targets():
    rng = np.random.default_rng(1)
    A = rng.normal(size=(60, 2))
    y = A[:, 0] ** 2 - A[:, 1]
    errors = []
    for n in (0, 1, 5, 20):
        start, trees = train_gradient_boosting(A, y, n, max_depth=2, learning_rate=0.3)
        errors.append(
            np.mean((predict_gradient_boosting(start, trees, 0.3, A) - y) ** 2)
        )
    assert errors[0] > errors[1] > errors[2] > errors[3]


def test_it_agrees_with_scikit_learn():
    # GradientBoostingRegressor(n_estimators=10, max_depth=2, learning_rate=0.3)
    # on the same rows.
    rng = np.random.default_rng(6)
    A = rng.normal(size=(50, 2)).round(3)
    y = 2 * A[:, 0] - A[:, 1] ** 2 + rng.normal(scale=0.2, size=50)
    start, trees = train_gradient_boosting(
        A, y, n_trees=10, max_depth=2, learning_rate=0.3
    )
    got = predict_gradient_boosting(start, trees, 0.3, A)
    assert np.isclose(np.mean((got - y) ** 2), 0.1486914894)


def test_the_targets_are_left_as_they_were():
    y = Y.copy()
    train_gradient_boosting(X, y, n_trees=3, max_depth=1, learning_rate=0.5)
    assert np.array_equal(y, Y)

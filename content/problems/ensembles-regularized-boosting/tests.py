import time

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
find_best_regularized_split = _module.find_best_regularized_split
build_regularized_tree = _module.build_regularized_tree
split_gain = _module.xgboost_split_gain
predict_regression_tree = load_solution(
    "decision-trees-regression-trees"
).predict_regression_tree

X = np.array([[5.0], [2.0], [8.0], [1.0], [2.0]])
G = np.array([2.0, -1.0, 4.0, -3.0, -2.0])
H = np.ones(5)


def slow(X, g, h, lam):
    """Every threshold of every feature by itself."""
    best = None
    for j in range(X.shape[1]):
        values = np.unique(X[:, j])
        for t in (values[:-1] + values[1:]) / 2:
            gain = split_gain(g, h, X[:, j] <= t, lam)
            if gain > (best[2] if best else 0) + 1e-12:
                best = (j, float(t), gain)
    return best


def same(got, want):
    return (
        got is None
        if want is None
        else got[:2] == want[:2] and np.isclose(got[2], want[2])
    )


def test_the_table_of_the_page():
    # On the left -6 and 3 rows, on the right 6 and 2 rows: (36 / 4 + 36 / 3 - 0) / 2.
    assert same(find_best_regularized_split(X, G, H, lam=1.0), (0, 3.5, 10.5))


def test_there_is_no_border_between_equal_values():
    # The best place would be in the middle of the three rows with a 2.
    X2 = np.array([[1.0], [2.0], [2.0], [2.0], [3.0]])
    g = np.array([-5.0, -5.0, 0.0, 5.0, 5.0])
    feature, threshold, gain = find_best_regularized_split(X2, g, H, lam=1.0)
    assert threshold in (1.5, 2.5) and np.isclose(
        gain, split_gain(g, H, X2[:, 0] <= threshold, 1.0)
    )


def test_a_feature_with_one_value_offers_nothing():
    assert find_best_regularized_split(np.ones((5, 2)), G, H, lam=1.0) is None
    got = find_best_regularized_split(
        np.column_stack([np.ones(5), X[:, 0]]), G, H, lam=1.0
    )
    assert same(got, (1, 3.5, 10.5))


def test_a_single_row_cannot_be_divided():
    assert find_best_regularized_split(X[:1], G[:1], H[:1], lam=1.0) is None


def test_rows_that_pull_alike_are_not_divided():
    assert find_best_regularized_split(X, np.ones(5), H, lam=1.0) is None
    assert find_best_regularized_split(X, np.zeros(5), H, lam=0.0) is None


def test_of_equal_gains_the_first_feature_and_the_lowest_threshold():
    X2 = np.array([[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]])
    g = np.array([0.1, -0.2, 0.1])
    assert find_best_regularized_split(X2, g, np.ones(3), lam=0.0)[:2] == (0, 1.5)


def test_the_second_derivative_and_the_penalty_count():
    h = np.array([0.1, 0.2, 0.05, 0.25, 0.1])
    for lam in (0.0, 0.3, 5.0):
        assert same(find_best_regularized_split(X, G, h, lam), slow(X, G, h, lam))


def test_it_finds_what_the_slow_way_finds():
    rng = np.random.default_rng(0)
    for _ in range(60):
        n = rng.integers(2, 25)
        A = rng.integers(0, 6, size=(n, 3)) / 2  # many equal values
        g, h = rng.normal(size=n), rng.uniform(0.1, 1, size=n)
        assert same(find_best_regularized_split(A, g, h, 0.5), slow(A, g, h, 0.5))


def test_a_tree_of_one_question():
    tree = build_regularized_tree(X, G, H, max_depth=1, lam=1.0)
    assert (tree["feature"], tree["threshold"]) == (0, 3.5)
    assert np.isclose(tree["left"]["prediction"], 1.5) and np.isclose(
        tree["right"]["prediction"], -2.0
    )


def test_without_a_penalty_it_is_the_tree_for_numbers():
    build = load_solution("decision-trees-regression-trees").build_regression_tree
    rng = np.random.default_rng(2)
    A, y = rng.normal(size=(40, 2)), rng.normal(size=40)
    ours, theirs = build_regularized_tree(A, -y, np.ones(40), 3, 0.0), build(A, y, 3)
    assert np.allclose(
        predict_regression_tree(ours, A), predict_regression_tree(theirs, A)
    )


def test_12000_values_take_one_pass():
    rng = np.random.default_rng(1)
    A, g = rng.normal(size=(12000, 1)), rng.normal(size=12000)
    fastest = min(
        timed(lambda: find_best_regularized_split(A, g, np.ones(12000), 1.0))
        for _ in range(2)
    )
    assert fastest < 0.5, (
        f"{fastest:.1f} seconds. One pass over the sorted rows takes about a thousandth of one."
    )


def timed(work):
    start = time.thread_time()
    work()
    return time.thread_time() - start


def test_the_rows_are_left_as_they_were():
    before = X.copy(), G.copy(), H.copy()
    build_regularized_tree(X, G, H, max_depth=3, lam=1.0)
    assert all(np.array_equal(a, b) for a, b in zip(before, (X, G, H)))

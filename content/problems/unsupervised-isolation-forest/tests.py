import numpy as np

from _load import load_solution

_module = load_solution(__file__)
build_isolation_tree = _module.build_isolation_tree
path_length = _module.path_length
anomaly_scores = _module.anomaly_scores
expected_cuts = _module.expected_cuts


def leaf(size=1):
    return {"leaf": True, "size": size}


def ask(threshold, left, right, feature=0):
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "left": left,
        "right": right,
    }


def leaves(tree, depth=0):
    if tree["leaf"]:
        return [(tree["size"], depth)]
    return leaves(tree["left"], depth + 1) + leaves(tree["right"], depth + 1)


def test_when_a_node_is_a_leaf():
    rng = np.random.default_rng(0)
    assert build_isolation_tree(np.arange(8.0).reshape(4, 2), 0, rng) == leaf(4)
    assert build_isolation_tree(np.array([[1.0, 2.0]]), 5, rng) == leaf(1)
    assert build_isolation_tree(np.ones((3, 2)), 5, rng) == leaf(3)


def test_every_row_ends_in_some_leaf():
    X = np.random.default_rng(1).normal(size=(50, 3))
    tree = build_isolation_tree(X, 6, np.random.default_rng(2))
    assert (
        sum(size for size, _ in leaves(tree)) == 50
        and max(depth for _, depth in leaves(tree)) <= 6
    )


def test_with_enough_depth_everybody_is_alone():
    X = np.random.default_rng(3).normal(size=(30, 2))
    assert all(
        size == 1
        for size, _ in leaves(build_isolation_tree(X, 100, np.random.default_rng(4)))
    )


def test_the_draws_follow_the_rules():
    X = np.random.default_rng(5).normal(size=(12, 3))

    def grow(rows, depth, rng):
        if depth == 0 or len(rows) <= 1:
            return leaf(len(rows))
        f = rng.integers(3)
        t = rng.uniform(rows[:, f].min(), rows[:, f].max())
        left = grow(rows[rows[:, f] < t], depth - 1, rng)
        return ask(t, left, grow(rows[rows[:, f] >= t], depth - 1, rng), f)

    assert build_isolation_tree(X, 4, np.random.default_rng(6)) == grow(
        X, 4, np.random.default_rng(6)
    )


def test_the_length_of_a_way_down():
    tree = ask(5.0, leaf(1), ask(0.0, leaf(1), leaf(1), feature=1))
    assert (
        path_length(tree, np.array([1.0, 9.0])) == 1
        and path_length(tree, np.array([5.0, -1.0])) == 2
    )


def test_rows_that_were_not_separated():
    assert np.isclose(
        path_length(ask(5.0, leaf(10), leaf(1)), np.array([1.0])), 1 + expected_cuts(10)
    )
    assert np.isclose(path_length(leaf(100), np.array([1.0])), expected_cuts(100))


def test_the_score_of_an_average_row():
    forest = [leaf(64), leaf(64)]
    assert np.allclose(anomaly_scores(forest, np.zeros((3, 1)), 64), 0.5)


def test_the_mean_is_taken_before_the_power():
    forest = [ask(0.5, leaf(1), leaf(1)), ask(0.5, ask(0.2, leaf(1), leaf(1)), leaf(1))]
    got = anomaly_scores(forest, np.array([[0.0], [1.0]]), 16)
    assert np.allclose(got, 2 ** (-np.array([1.5, 1.0]) / expected_cuts(16)))


def test_the_strange_ones_have_the_highest_scores():
    rng = np.random.default_rng(7)
    X = np.vstack([rng.normal(size=(150, 2)), [[7.0, 0.0], [0.0, -8.0]]])
    forest = [build_isolation_tree(X, 8, rng) for _ in range(60)]
    scores = anomaly_scores(forest, X, len(X))
    assert (
        set(np.argsort(scores)[-2:]) == {150, 151}
        and (scores > 0).all()
        and (scores <= 1).all()
    )


def test_the_unit_of_a_column_does_not_matter():
    X = np.random.default_rng(8).normal(size=(40, 2))
    a, b = (
        build_isolation_tree(T, 5, np.random.default_rng(9)) for T in (X, X * [1, 1000])
    )
    assert [path_length(a, x) for x in X] == [path_length(b, x) for x in X * [1, 1000]]

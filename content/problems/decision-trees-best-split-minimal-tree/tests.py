import numpy as np

from _load import load_solution

_module = load_solution(__file__)
find_best_split = _module.find_best_split
build_tree = _module.build_tree
predict_tree = _module.predict_tree

LEAF = {"leaf": True, "prediction": 0}


def depth(tree):
    return 0 if tree["leaf"] else 1 + max(depth(tree["left"]), depth(tree["right"]))


def test_one_feature_that_separates_two_labels():
    X, y = np.array([[4.0], [1.0], [3.0], [2.0]]), np.array([1, 0, 1, 0])
    feature, threshold, gain = find_best_split(X, y)
    assert (feature, threshold) == (0, 2.5) and np.isclose(gain, 0.5)


def test_the_feature_that_says_more_is_taken():
    X = np.array([[1.0, 9.0], [2.0, 9.5], [1.5, 2.0], [2.5, 1.0]])
    assert find_best_split(X, np.array([0, 0, 1, 1]))[:2] == (1, 5.5)


def test_values_that_come_up_twice_give_one_threshold():
    X, y = np.array([[1.0], [4.0], [4.0], [6.0]]), np.array([0, 1, 1, 1])
    assert find_best_split(X, y)[:2] == (0, 2.5)


def test_of_equal_gains_the_first_feature_and_the_lowest_threshold():
    X = np.array([[1.0, 5.0], [2.0, 6.0], [3.0, 7.0]])
    assert find_best_split(X[:2], np.array([0, 1]))[:2] == (0, 1.5)
    # 0 | 1 0 and 0 1 | 0 gain the same.
    assert find_best_split(X, np.array([0, 1, 0]))[:2] == (0, 1.5)


def test_no_question_gains_anything():
    X = np.array([[1.0], [2.0], [3.0]])
    assert find_best_split(X, np.array([1, 1, 1])) is None
    assert find_best_split(np.ones((4, 2)), np.array([0, 1, 0, 1])) is None


def test_a_leaf_says_the_most_frequent_label():
    X = np.array([[1.0], [2.0], [3.0], [4.0], [5.0]])
    assert build_tree(X, np.array([7, 2, 7, 2, 7]), max_depth=0) == {
        "leaf": True,
        "prediction": 7,
    }
    assert build_tree(X[:4], np.array([7, 2, 7, 2]), max_depth=0) == {
        "leaf": True,
        "prediction": 2,
    }


def test_a_pure_group_is_a_leaf_at_once():
    assert build_tree(np.array([[1.0], [2.0]]), np.array([3, 3]), max_depth=5) == {
        "leaf": True,
        "prediction": 3,
    }


def test_two_questions_for_a_corner():
    X = np.array([[1.0, 1.0], [1.0, -1.0], [-1.0, 1.0], [-1.0, -1.0]] * 3)
    y = np.array([1, 0, 0, 0] * 3)
    tree = build_tree(X, y, max_depth=2)
    assert tree["leaf"] is False and tree["left"] == LEAF
    assert np.array_equal(predict_tree(tree, X), y)


def test_the_tree_is_never_deeper_than_allowed():
    rng = np.random.default_rng(1)
    X, y = rng.normal(size=(80, 3)), rng.integers(0, 2, size=80)
    for most in (1, 2, 3):
        assert depth(build_tree(X, y, most)) == most


def test_the_same_row_with_two_labels_ends_in_a_leaf():
    X = np.array([[1.0, 2.0], [1.0, 2.0], [1.0, 2.0], [3.0, 2.0]])
    tree = build_tree(X, np.array([0, 1, 1, 0]), max_depth=50)
    assert np.array_equal(predict_tree(tree, X), [1, 1, 1, 0])


def test_no_first_question_helps_and_the_tree_gives_up():
    X = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]] * 5)
    assert build_tree(X, np.array([0, 1, 1, 0] * 5), max_depth=9) == LEAF


def test_rows_go_down_a_tree_that_was_written_by_hand():
    tree = {
        "leaf": False,
        "feature": 0,
        "threshold": 5.0,
        "left": {"leaf": True, "prediction": 0},
        "right": {
            "leaf": False,
            "feature": 1,
            "threshold": 0.0,
            "left": {"leaf": True, "prediction": 1},
            "right": {"leaf": True, "prediction": 2},
        },
    }
    X = np.array([[1.0, 9.0], [5.0, 9.0], [5.1, 0.0], [8.0, 0.1]])
    assert np.array_equal(predict_tree(tree, X), [0, 0, 1, 2])


def groups(tree, X):
    """How many rows end in each leaf."""
    if tree["leaf"]:
        return [len(X)]
    left = X[:, tree["feature"]] <= tree["threshold"]
    return groups(tree["left"], X[left]) + groups(tree["right"], X[~left])


def test_it_agrees_with_scikit_learn():
    # From DecisionTreeClassifier(max_depth=3, random_state=0).
    rng = np.random.default_rng(3)
    X = rng.normal(size=(80, 2)).round(3)
    y = ((X[:, 0] > 0.2) & (X[:, 1] < 0.7)).astype(int)
    y[rng.choice(80, size=8, replace=False)] ^= 1
    tree = build_tree(X, y, max_depth=3)
    assert sorted(groups(tree, X)) == [1, 1, 2, 4, 10, 24, 38]
    assert int((predict_tree(tree, X) != y).sum()) == 5

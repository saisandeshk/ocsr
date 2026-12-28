import numpy as np
import pytest

from _load import load_solution

feature_importances = load_solution(__file__).feature_importances
LEAVES = [{"leaf": True, "prediction": k} for k in (0, 1)]


def ask(feature, threshold, left=LEAVES[0], right=LEAVES[1]):
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "left": left,
        "right": right,
    }


def test_a_single_leaf_gives_zeros():
    got = feature_importances(LEAVES[0], np.zeros((4, 3)), np.zeros(4, dtype=int), 3)
    assert got.tolist() == [0, 0, 0]


def test_the_only_question_gets_everything():
    X = np.array([[5.0, 1.0], [5.0, 2.0], [5.0, 8.0], [5.0, 9.0]])
    got = feature_importances(ask(1, 5.0), X, np.array([0, 0, 1, 1]), 2)
    assert np.allclose(got, [0, 1])


def test_two_questions_by_hand():
    # The first one leaves 4 pure rows on the left, and 1, 1, 0, 0 on the right.
    X = np.array(
        [[0, 0], [0, 0], [0, 1], [0, 1], [1, 0], [1, 0], [1, 1], [1, 1]], dtype=float
    )
    y = np.array([0, 0, 0, 0, 0, 0, 1, 1])
    tree = ask(0, 0.5, LEAVES[0], ask(1, 0.5))
    # Gini: 0.375 before, 0.25 after the first. Then 0.5 is gained on half of the rows.
    assert np.allclose(
        feature_importances(tree, X, y, 2), [0.125 / 0.375, 0.25 / 0.375]
    )


def test_a_column_that_is_asked_twice_adds_up():
    X = np.array(
        [[1.0, 0.0], [2.0, 0.0], [3.0, 1.0], [4.0, 1.0], [5.0, 0.0], [6.0, 0.0]]
    )
    y = np.array([0, 0, 1, 1, 0, 1])
    tree = ask(0, 2.5, LEAVES[0], ask(1, 0.5, ask(0, 5.5), LEAVES[1]))
    # 1/2 - 1/4; then 3/8 - 1/4 on 4 of 6 rows; then 1/2 on 2 of 6 rows.
    parts = np.array([0.25 + 0.5 / 3, 0.125 * 4 / 6])
    assert np.allclose(feature_importances(tree, X, y, 2), parts / parts.sum())


def test_a_value_at_the_threshold_goes_left():
    X, y = np.array([[1.0], [2.0], [3.0]]), np.array([0, 0, 1])
    tree = ask(0, 2.0)
    assert np.allclose(feature_importances(tree, X, y, 1), [1.0])
    tree = ask(0, 2.0, ask(0, 1.0, LEAVES[0], LEAVES[0]))
    assert np.allclose(feature_importances(tree, X, y, 1), [1.0])


def test_noise_beats_the_useful_column_in_a_deep_tree():
    build_tree = load_solution("decision-trees-best-split-minimal-tree").build_tree
    rng = np.random.default_rng(1)
    useful = rng.integers(0, 2, 150)
    y = np.where(rng.random(150) < 0.7, useful, 1 - useful)
    X = np.column_stack([useful, rng.random(150)])
    shallow, deep = (feature_importances(build_tree(X, y, d), X, y, 2) for d in (1, 30))
    assert shallow[0] == 1 and deep[1] > 0.6 and np.isclose(deep.sum(), 1)


def test_it_agrees_with_scikit_learn():
    tree = pytest.importorskip("sklearn.tree")
    rng = np.random.default_rng(2)
    X = rng.normal(size=(120, 4))
    y = (X[:, 0] + 2 * X[:, 2] > 0).astype(int) + (X[:, 3] > 1)

    def copy(t, i=0):
        if t.children_left[i] < 0:
            return LEAVES[0]
        return ask(
            int(t.feature[i]),
            t.threshold[i],
            copy(t, t.children_left[i]),
            copy(t, t.children_right[i]),
        )

    model = tree.DecisionTreeClassifier(max_depth=5, random_state=0).fit(X, y)
    assert np.allclose(
        feature_importances(copy(model.tree_), X.astype(np.float32), y, 4),
        model.feature_importances_,
    )


def test_rows_and_tree_stay_as_they_are():
    X, y, tree = np.array([[1.0], [2.0]]), np.array([0, 1]), ask(0, 1.5)
    feature_importances(tree, X, y, 1)
    assert X.tolist() == [[1], [2]] and y.tolist() == [0, 1] and tree == ask(0, 1.5)

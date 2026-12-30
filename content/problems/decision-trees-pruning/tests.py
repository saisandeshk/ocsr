import copy

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
build_tree_pre_pruned = _module.build_tree_pre_pruned
prune_tree = _module.prune_tree
predict_tree = load_solution("decision-trees-best-split-minimal-tree").predict_tree

X = np.arange(1.0, 9.0)[:, None]
Y = np.array([0, 1, 0, 0, 1, 1, 1, 1])


def leaf(label):
    return {"leaf": True, "prediction": label, "default": label}


def ask(threshold, left, right, default=0, feature=0):
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "default": default,
        "left": left,
        "right": right,
    }


def nodes(tree):
    yield tree
    if not tree["leaf"]:
        yield from nodes(tree["left"])
        yield from nodes(tree["right"])


def mistakes(tree, X, y):
    return int((predict_tree(tree, X) != y).sum())


def test_without_a_limit_it_learns_everything_by_heart():
    tree = build_tree_pre_pruned(X, Y, max_depth=9)
    assert mistakes(tree, X, Y) == 0
    assert sum(n["leaf"] for n in nodes(tree)) == 4


def test_the_depth_is_limited_on_both_sides():
    # One label on each side of 4.5 is wrong, and one question cannot mend that.
    y = np.array([0, 1, 0, 0, 1, 1, 0, 1])
    assert build_tree_pre_pruned(X, y, max_depth=0) == leaf(0)
    assert build_tree_pre_pruned(X, y, max_depth=1) == ask(4.5, leaf(0), leaf(1))


def test_a_question_that_leaves_too_few_rows_is_not_asked():
    tree = build_tree_pre_pruned(X, Y, max_depth=9, min_samples_leaf=2)
    assert tree == ask(4.5, ask(2.5, leaf(0), leaf(0)), leaf(1), default=1)
    # One row on the left of the best question, five on the right.
    assert build_tree_pre_pruned(
        X[:6], np.array([1, 0, 0, 0, 0, 0]), 9, min_samples_leaf=2
    ) == leaf(0)


def test_exactly_as_many_rows_as_needed_are_enough():
    y = np.array([0, 0, 1, 1])
    assert build_tree_pre_pruned(X[:4], y, 9, min_samples_leaf=2) == ask(
        2.5, leaf(0), leaf(1)
    )
    assert build_tree_pre_pruned(X[:4], y, 9, min_samples_leaf=3) == leaf(0)


def test_each_node_remembers_its_most_frequent_label():
    tree = build_tree_pre_pruned(X, Y, max_depth=9)
    assert (tree["default"], tree["left"]["default"], tree["right"]["default"]) == (
        1,
        0,
        1,
    )
    assert all(n["prediction"] == n["default"] for n in nodes(tree) if n["leaf"])


def test_an_accident_is_cut_away():
    tree = build_tree_pre_pruned(X, Y, max_depth=9)
    small = prune_tree(
        tree, np.array([[1.9], [2.2], [3.0], [6.0]]), np.array([0, 0, 0, 1])
    )
    assert small == ask(4.5, leaf(0), leaf(1), default=1)


def test_a_question_that_helps_stays():
    tree = ask(4.5, leaf(0), leaf(1))
    assert prune_tree(tree, np.array([[2.0], [7.0]]), np.array([0, 1])) == tree


def test_the_smaller_tree_wins_a_draw():
    # The branch and the leaf both make one mistake.
    tree = ask(4.5, leaf(0), leaf(1), default=0)
    assert prune_tree(
        tree, np.array([[2.0], [6.0], [7.0]]), np.array([0, 0, 1])
    ) == leaf(0)


def test_what_a_new_leaf_says_comes_from_the_training_rows():
    # Two of the three new rows have the label 1, but the training rows had mostly 0.
    tree = ask(4.5, leaf(1), leaf(0), default=0)
    assert prune_tree(
        tree, np.array([[2.0], [6.0], [7.0]]), np.array([0, 1, 1])
    ) == leaf(0)


def test_a_branch_that_no_new_row_visits_goes():
    tree = ask(4.5, leaf(0), ask(6.5, leaf(1), leaf(0), default=1), default=0)
    got = prune_tree(tree, np.array([[1.0], [2.0]]), np.array([0, 0]))
    assert got == leaf(0)


def test_the_bad_questions_go_first_and_the_good_one_stays():
    # Judged from the top as it is, the tree makes 3 mistakes and the leaf only 2.
    tree = ask(
        4.5,
        ask(2.5, leaf(1), leaf(0), default=0),
        ask(6.5, leaf(1), leaf(0), default=1),
        default=0,
    )
    X_val = np.array([[1.0], [2.0], [3.0], [4.0], [6.0], [7.0]])
    y_val = np.array([0, 0, 0, 0, 1, 1])
    assert mistakes(tree, X_val, y_val) == 3
    assert prune_tree(tree, X_val, y_val) == ask(4.5, leaf(0), leaf(1), default=0)


def test_the_tree_that_was_given_is_not_changed():
    tree = build_tree_pre_pruned(X, Y, max_depth=9)
    before = copy.deepcopy(tree)
    prune_tree(tree, X, 1 - Y)
    assert tree == before


def test_it_never_makes_more_mistakes_on_the_new_rows():
    rng = np.random.default_rng(0)
    for _ in range(6):
        A, B = rng.normal(size=(60, 2)), rng.normal(size=(40, 2))
        truth = lambda Z: (Z[:, 0] > 0).astype(int)  # noqa: E731
        y = truth(A) ^ (rng.random(60) < 0.2)
        tree = build_tree_pre_pruned(A, y, max_depth=20)
        small = prune_tree(tree, B, truth(B))
        assert mistakes(small, B, truth(B)) <= mistakes(tree, B, truth(B))
        assert len(list(nodes(small))) < len(list(nodes(tree)))

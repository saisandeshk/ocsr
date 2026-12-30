import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
random_split, extra_tree = mod.random_split, mod.extra_tree


class Fixed:
    """Draws what one wants: these columns, and thresholds at this
    share of the range."""

    def __init__(self, columns, share):
        self.columns, self.share, self.ranges = columns, share, []

    def choice(self, D, size, replace):
        assert replace is False and size <= D
        return np.array(self.columns[:size])

    def uniform(self, low, high):
        self.ranges.append((float(low), float(high)))
        return low + self.share * (high - low)


def leaves(node):
    return [node] if node["leaf"] else leaves(node["left"]) + leaves(node["right"])


def follow(node, row):
    while not node["leaf"]:
        node = (
            node["left"] if row[node["feature"]] <= node["threshold"] else node["right"]
        )
    return node["prediction"]


def test_the_threshold_lies_in_the_range_of_the_column():
    X, y = np.array([[2.0, 0.0], [4.0, 0.0], [10.0, 1.0]]), np.array([0, 0, 1])
    rng = Fixed([0, 1], 0.5)
    assert random_split(X, y, 1, rng) == (
        0,
        6.0,
        pytest.approx(4 / 9),
    ) and rng.ranges == [(2.0, 10.0)]


def test_the_best_of_the_drawn_questions_is_taken():
    X, y = (
        np.array([[0.0, 0.0], [1.0, 5.0], [8.0, 5.0], [9.0, 0.0]]),
        np.array([0, 0, 1, 1]),
    )
    assert random_split(X, y, 2, Fixed([1, 0], 0.5)) == (0, 4.5, 0.5)
    assert random_split(X, y, 1, Fixed([1, 0], 0.5)) == (1, 2.5, 0.0)


def test_of_equally_good_questions_the_first_drawn_wins():
    X, y = np.array([[0.0, 0.0], [2.0, 4.0]]), np.array([0, 1])
    assert random_split(X, y, 2, Fixed([1, 0], 0.5)) == (1, 2.0, 0.5)
    assert random_split(X, y, 2, Fixed([0, 1], 0.5)) == (0, 1.0, 0.5)


def test_a_constant_column_is_no_question():
    X, y = np.array([[3.0, 1.0], [3.0, 2.0]]), np.array([0, 1])
    rng = Fixed([0, 1], 0.5)
    assert random_split(X, y, 2, rng)[0] == 1 and len(rng.ranges) == 1
    assert random_split(X[:, :1], y, 1, Fixed([0], 0.5)) is None


def test_no_side_is_ever_empty():
    X, y = np.array([[1.0], [np.nextafter(1.0, 2.0)]]), np.array([0, 1])
    assert random_split(X, y, 1, Fixed([0], 1.0)) == (0, 1.0, 0.5)
    for seed in range(20):
        tree = extra_tree(X, y, 1, np.random.default_rng(seed))
        assert (tree["left"]["prediction"], tree["right"]["prediction"]) == (0, 1)


def test_the_draws_come_in_the_order_that_was_agreed():
    rng = np.random.default_rng(0)
    X, y = rng.normal(size=(20, 4)), rng.integers(0, 2, size=20)
    a, b = np.random.default_rng(5), np.random.default_rng(5)
    feature, threshold, _ = random_split(X, y, 3, a)
    drawn = {
        int(f): b.uniform(X[:, f].min(), X[:, f].max())
        for f in b.choice(4, size=3, replace=False)
    }
    assert drawn[feature] == pytest.approx(threshold) and a.random() == b.random()


def test_a_pure_node_is_a_leaf():
    assert extra_tree(np.eye(3), np.array([2, 2, 2]), 1, np.random.default_rng(0)) == {
        "leaf": True,
        "prediction": 2,
    }


def test_equal_rows_with_different_labels_end_in_a_leaf():
    X = np.ones((5, 2))
    got = extra_tree(X, np.array([3, 1, 3, 1, 0]), 2, np.random.default_rng(0))
    assert got == {"leaf": True, "prediction": 1}


def test_a_full_tree_knows_its_training_rows():
    rng = np.random.default_rng(1)
    X, y = rng.normal(size=(80, 3)), rng.integers(0, 3, size=80)
    tree = extra_tree(X, y, 2, rng)
    assert [follow(tree, x) for x in X] == y.tolist() and 3 < len(leaves(tree)) <= 80


def test_many_poor_trees_are_better_than_a_careful_one():
    rng = np.random.default_rng(2)
    X, X_new = rng.uniform(-1, 1, size=(150, 2)), rng.uniform(-1, 1, size=(400, 2))
    truth, y_new = ((A**2).sum(axis=1) < 0.6 for A in (X, X_new))
    y = (truth ^ (rng.random(150) < 0.15)).astype(int)
    answers = np.array(
        [
            [follow(extra, x) for x in X_new]
            for extra in (extra_tree(X, y, 1, rng) for _ in range(40))
        ]
    )
    careful = load_solution("decision-trees-best-split-minimal-tree").build_tree(
        X, y, 100
    )
    single = np.mean([follow(careful, x) == t for x, t in zip(X_new, y_new)])
    together = ((answers.mean(axis=0) > 0.5) == y_new).mean()
    assert together > single + 0.02 and together > (answers == y_new).mean() + 0.05


def test_the_rows_stay_as_they_are():
    X, y = np.array([[1.0], [2.0], [3.0]]), np.array([0, 1, 0])
    extra_tree(X, y, 1, np.random.default_rng(0))
    assert X.tolist() == [[1], [2], [3]] and y.tolist() == [0, 1, 0]

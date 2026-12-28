import numpy as np

from _load import load_solution

random_forest_predict = load_solution(__file__).random_forest_predict


def leaf(label):
    return {"leaf": True, "prediction": label}


def ask(threshold, low=0, high=1):
    return {
        "leaf": False,
        "feature": 0,
        "threshold": threshold,
        "left": leaf(low),
        "right": leaf(high),
    }


ROWS = np.array([[1.0], [2.5], [4.0], [9.0]])


def test_all_trees_agree():
    assert random_forest_predict([leaf(1)] * 3, ROWS).tolist() == [1, 1, 1, 1]


def test_two_outvote_the_third():
    assert random_forest_predict([leaf(0), leaf(1), leaf(1)], ROWS[:1]).tolist() == [1]


def test_each_row_has_a_vote_of_its_own():
    assert random_forest_predict([ask(2.0), ask(3.0), ask(6.0)], ROWS).tolist() == [
        0,
        0,
        1,
        1,
    ]


def test_a_forest_of_one_tree_is_that_tree():
    assert random_forest_predict([ask(3.0)], ROWS).tolist() == [0, 0, 1, 1]


def test_in_a_draw_the_smallest_label_wins():
    assert random_forest_predict([leaf(2), leaf(1)], ROWS[:1]).tolist() == [1]
    assert random_forest_predict(
        [leaf(5), leaf(3), leaf(5), leaf(3), leaf(9)], ROWS[:1]
    ).tolist() == [3]


def test_most_votes_need_not_be_half_of_them():
    trees = [leaf(0), leaf(1), leaf(2), leaf(2), leaf(3)]
    assert random_forest_predict(trees, ROWS[:2]).tolist() == [2, 2]


def test_labels_with_gaps_and_below_0():
    trees = [ask(3.0, -1, 7), ask(5.0, -1, 7), ask(2.0, -1, 7)]
    assert random_forest_predict(trees, ROWS).tolist() == [-1, -1, 7, 7]


def test_as_many_trees_as_rows():
    # A square table of votes: a count along the wrong axis has the right shape here.
    trees = [ask(2.0, 3, 4), ask(3.0, 3, 4), ask(6.0, 3, 4), leaf(5)]
    assert random_forest_predict(trees, ROWS).tolist() == [3, 3, 4, 4]


def test_a_large_forest_against_a_count_by_hand():
    rng = np.random.default_rng(0)
    trees = [
        ask(t, int(a), int(b))
        for t, (a, b) in zip(rng.normal(size=60), rng.integers(0, 4, size=(60, 2)))
    ]
    rows = rng.normal(size=(25, 1))
    got = random_forest_predict(trees, rows)
    for row, label in zip(rows[:, 0], got):
        votes = [
            t["left"]["prediction"]
            if row <= t["threshold"]
            else t["right"]["prediction"]
            for t in trees
        ]
        assert label == min(set(votes), key=lambda v: (-votes.count(v), v))

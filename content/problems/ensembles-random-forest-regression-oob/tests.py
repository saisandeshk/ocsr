import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
bootstrap_sample_with_oob = _module.bootstrap_sample_with_oob
oob_error = _module.oob_error
train_random_forest_regressor = _module.train_random_forest_regressor
predict_random_forest_regressor = _module.predict_random_forest_regressor


def leaf(number):
    return {"leaf": True, "prediction": number}


def test_a_row_is_either_drawn_or_new():
    X, y = np.arange(30.0)[:, None], np.arange(30.0)
    for seed in range(10):
        rows, numbers, new = bootstrap_sample_with_oob(X, y, seed=seed)
        assert rows.shape == (30, 1) and np.array_equal(rows[:, 0], numbers)
        assert sorted({*numbers.astype(int).tolist(), *new.tolist()}) == list(range(30))
        assert not {*numbers.astype(int).tolist()} & {*new.tolist()}
        assert new.tolist() == sorted(new.tolist())


def test_a_seed_gives_the_same_sample_each_time():
    _, numbers, new = bootstrap_sample_with_oob(
        np.zeros((8, 1)), np.arange(8.0), seed=0
    )
    assert numbers.tolist() == [6, 5, 4, 2, 2, 0, 0, 0] and new.tolist() == [1, 3, 7]


def test_about_a_third_is_new():
    X, y = np.zeros((400, 1)), np.zeros(400)
    share = np.mean(
        [len(bootstrap_sample_with_oob(X, y, seed=s)[2]) / 400 for s in range(20)]
    )
    assert abs(share - 0.368) < 0.02


def test_the_table_of_the_page():
    forest = [(leaf(2.0), np.array([0, 2])), (leaf(4.0), np.array([1, 2]))]
    assert np.isclose(
        oob_error(forest, np.zeros((3, 1)), np.array([3.0, 5.0, 10.0])), 17.0
    )


def test_only_trees_that_do_not_know_a_row_are_asked():
    # The second tree would be right about row 0, but it has seen it.
    forest = [(leaf(0.0), np.array([0])), (leaf(5.0), np.array([1]))]
    assert np.isclose(oob_error(forest, np.zeros((2, 1)), np.array([5.0, 5.0])), 12.5)


def test_a_row_that_every_tree_knows_is_left_out():
    forest = [(leaf(1.0), np.array([0]))]
    assert np.isclose(oob_error(forest, np.zeros((2, 1)), np.array([3.0, 1000.0])), 4.0)


def test_a_tree_that_has_drawn_everything_has_no_say():
    nothing = np.array([], dtype=int)
    forest = [(leaf(9.0), nothing), (leaf(1.0), np.array([0, 1]))]
    assert np.isclose(oob_error(forest, np.zeros((2, 1)), np.array([1.0, 1.0])), 0.0)
    assert math.isnan(
        oob_error([(leaf(9.0), nothing)], np.zeros((2, 1)), np.array([1.0, 1.0]))
    )


def test_each_tree_gets_the_rows_that_belong_to_it():
    # A tree with a question: the rows have to be the right ones, not the first ones.
    tree = {
        "leaf": False,
        "feature": 0,
        "threshold": 1.5,
        "left": leaf(0.0),
        "right": leaf(10.0),
    }
    X = np.array([[0.0], [1.0], [2.0], [3.0]])
    assert np.isclose(
        oob_error([(tree, np.array([1, 3]))], X, np.array([7.0, 0.0, 7.0, 10.0])), 0.0
    )


def test_it_comes_close_to_the_error_on_new_rows():
    rng = np.random.default_rng(5)
    X, Z = rng.normal(size=(120, 2)), rng.normal(size=(300, 2))
    y, t = (A[:, 0] ** 2 + rng.normal(scale=0.5, size=len(A)) for A in (X, Z))
    forest = train_random_forest_regressor(X, y, n_trees=25, max_depth=8, seed=1)
    new = np.mean((predict_random_forest_regressor(forest, Z) - t) ** 2)
    known = np.mean((predict_random_forest_regressor(forest, X) - y) ** 2)
    assert abs(oob_error(forest, X, y) - new) < abs(known - new) / 2


def test_the_result_is_a_float():
    assert (
        type(oob_error([(leaf(1.0), np.array([0]))], np.zeros((1, 1)), np.array([2.0])))
        is float
    )

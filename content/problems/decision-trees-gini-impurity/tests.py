import numpy as np

from _load import load_solution

gini_impurity = load_solution(__file__).gini_impurity


def test_a_pure_group_has_0():
    assert gini_impurity(np.array([1, 1, 1, 1])) == 0.0
    assert gini_impurity(np.array([42])) == 0.0


def test_half_and_half_is_one_half():
    assert np.isclose(gini_impurity(np.array([0, 1, 0, 1, 1, 0])), 0.5)


def test_one_in_ten_is_different():
    # 1 - (0.81 + 0.01)
    assert np.isclose(gini_impurity(np.array([0] * 9 + [1])), 0.18)


def test_three_labels_equally_often():
    assert np.isclose(gini_impurity(np.array([0, 1, 2] * 4)), 2 / 3)


def test_labels_with_gaps_and_below_0():
    assert np.isclose(
        gini_impurity(np.array([-5, 900000, -5, 7, 7])), 1 - (0.16 + 0.04 + 0.16)
    )


def test_labels_can_be_words():
    assert np.isclose(gini_impurity(np.array(["cat", "dog", "cat", "cat"])), 0.375)


def test_an_empty_group_has_0():
    with np.errstate(all="raise"):
        assert gini_impurity(np.array([], dtype=int)) == 0.0


def test_it_is_the_chance_that_two_draws_differ():
    rng = np.random.default_rng(0)
    for kinds in (2, 3, 6):
        labels = rng.integers(0, kinds, size=50)
        differ = np.mean(labels[:, None] != labels[None, :])  # all 2500 pairs of draws
        assert np.isclose(gini_impurity(labels), differ)


def test_the_result_is_a_float():
    assert type(gini_impurity(np.array([0, 1, 1]))) is float
    assert type(gini_impurity(np.array([], dtype=int))) is float

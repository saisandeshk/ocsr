import numpy as np

from _load import load_solution

information_gain = load_solution(__file__).information_gain


def test_a_question_that_separates_everybody():
    parent = np.array([0, 0, 1, 1])
    assert np.isclose(information_gain(parent, parent[:2], parent[2:]), 0.5)


def test_two_pure_groups_of_different_size():
    parent = np.array([0, 0, 0, 0, 0, 0, 1, 1])
    assert np.isclose(information_gain(parent, parent[:6], parent[6:]), 0.375)


def test_a_question_that_changes_nothing():
    parent = np.array([0, 1, 0, 1, 0, 1])
    assert np.isclose(
        information_gain(parent, np.array([0, 1]), np.array([0, 1, 0, 1])), 0.0
    )


def test_the_larger_group_counts_more():
    # Before: 0.375. After: 6/8 of 10/36, and 2/8 of 0.5.
    parent = np.array([0, 0, 0, 0, 0, 1, 0, 1])
    want = 0.375 - (6 / 8 * 10 / 36 + 2 / 8 * 0.5)
    assert np.isclose(information_gain(parent, parent[:6], parent[6:]), want)


def test_splitting_off_one_member_gains_little():
    parent = np.array([0, 1] * 50)
    got = information_gain(parent, parent[:1], parent[1:])
    assert 0 < got < 0.006


def test_everybody_goes_to_one_side():
    parent, nobody = np.array([0, 0, 1, 1, 1]), np.array([], dtype=int)
    assert np.isclose(information_gain(parent, parent, nobody), 0.0)
    assert np.isclose(information_gain(parent, nobody, parent), 0.0)


def test_the_gain_is_never_below_0():
    rng = np.random.default_rng(0)
    for _ in range(200):
        parent = rng.integers(0, rng.integers(2, 5), size=rng.integers(4, 40))
        cut = rng.integers(0, len(parent) + 1)
        assert information_gain(parent, parent[:cut], parent[cut:]) > -1e-12


def test_a_group_with_three_labels():
    # Before: 2/3. After: a pure group of 2, and one of 4 with two halves.
    parent = np.array([0, 0, 1, 1, 2, 2])
    assert np.isclose(
        information_gain(parent, parent[:2], parent[2:]), 2 / 3 - 4 / 6 * 0.5
    )

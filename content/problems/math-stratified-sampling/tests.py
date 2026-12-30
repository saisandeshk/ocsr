import numpy as np
import pytest
from _load import load_solution

stratified_split = load_solution(__file__).stratified_split

RARE = np.array([1] * 20 + [0] * 980)


def test_every_class_gives_its_share():
    for seed in range(10):
        train, test = stratified_split(RARE, 0.2, seed)
        assert (len(train), len(test)) == (800, 200) and RARE[test].sum() == 4


def test_every_row_is_in_one_of_the_two():
    train, test = stratified_split(RARE, 0.3, seed=1)
    assert sorted([*train, *test]) == list(range(1000))


def test_the_rows_come_sorted():
    train, test = stratified_split(np.array([0, 1] * 30), 0.4, seed=2)
    assert (np.diff(train) > 0).all() and (np.diff(test) > 0).all()


def test_a_small_class_is_in_both_parts():
    labels = np.array([0] * 50 + [1] * 2 + [2] * 3)
    train, test = stratified_split(labels, 0.1, seed=0)
    assert set(labels[train]) == set(labels[test]) == {0, 1, 2}
    train, test = stratified_split(labels, 0.95, seed=0)
    assert set(labels[train]) == set(labels[test]) == {0, 1, 2}


def test_the_share_of_a_class_is_rounded():
    # A fifth of 8 is 1.6, and a fifth of 12 is 2.4.
    labels = np.array([0] * 8 + [1] * 12)
    _, test = stratified_split(labels, 0.2, seed=0)
    assert np.bincount(labels[test]).tolist() == [2, 2]


def test_the_seed_decides_which_rows():
    a, b, c = (stratified_split(RARE, 0.2, seed)[1] for seed in (5, 5, 6))
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_the_draw_follows_the_rules():
    labels = np.array(["b", "a", "b", "a", "a", "b", "b", "a", "a", "a"])
    rng = np.random.default_rng(3)
    want = [
        *rng.choice([1, 3, 4, 7, 8, 9], size=3, replace=False),
        *rng.choice([0, 2, 5, 6], size=2, replace=False),
    ]
    assert stratified_split(labels, 0.5, seed=3)[1].tolist() == sorted(want)


def test_all_rows_are_drawn_sooner_or_later():
    labels = np.array([0] * 6 + [1] * 4)
    seen = {
        row
        for seed in range(60)
        for row in stratified_split(labels, 0.25, seed)[1].tolist()
    }
    assert seen == set(range(10))


def test_a_class_with_a_single_row_is_an_error():
    with pytest.raises(ValueError):
        stratified_split(np.array([0, 0, 0, 1]), 0.5, seed=0)


def test_the_labels_are_left_as_they_were():
    labels = np.array([1, 0, 1, 0])
    stratified_split(labels, 0.5, seed=0)
    assert labels.tolist() == [1, 0, 1, 0]

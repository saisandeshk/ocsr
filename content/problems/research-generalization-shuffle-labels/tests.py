import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
corrupt, expected = mod.corrupt, mod.expected_agreement
Y = np.random.default_rng(0).integers(0, 5, 20_000)


def test_nothing_and_everything_can_be_replaced():
    noisy, replaced = corrupt(Y, 0.0, 5, np.random.default_rng(1))
    assert np.array_equal(noisy, Y) and not replaced.any()
    noisy, replaced = corrupt(Y, 1.0, 5, np.random.default_rng(1))
    assert replaced.all() and abs((noisy == Y).mean() - 0.2) < 0.02


def test_labels_that_were_not_replaced_are_the_old_ones():
    noisy, replaced = corrupt(Y, 0.4, 5, np.random.default_rng(2))
    assert replaced.dtype == bool and np.array_equal(noisy[~replaced], Y[~replaced])
    assert abs(replaced.mean() - 0.4) < 0.02


def test_the_new_labels_are_spread_evenly():
    noisy, replaced = corrupt(
        np.zeros(20_000, dtype=int), 0.5, 4, np.random.default_rng(3)
    )
    shares = np.bincount(noisy[replaced], minlength=4) / replaced.sum()
    assert np.allclose(shares, 0.25, atol=0.02), "the old class can be drawn as well"


def test_no_class_is_out_of_range():
    noisy, _ = corrupt(np.full(3000, 2), 1.0, 3, np.random.default_rng(4))
    assert set(noisy.tolist()) == {0, 1, 2}


def test_whether_a_label_is_replaced_does_not_depend_on_it():
    _, replaced = corrupt(Y, 0.3, 5, np.random.default_rng(5))
    assert np.allclose([replaced[Y == c].mean() for c in range(5)], 0.3, atol=0.04)


def test_the_expected_agreement_is_what_one_sees():
    assert (
        math.isclose(expected(0.3, 10), 0.73)
        and expected(0, 7) == 1
        and math.isclose(expected(1, 7), 1 / 7)
    )
    for share in (0.2, 0.7):
        noisy, _ = corrupt(Y, share, 5, np.random.default_rng(6))
        assert abs((noisy == Y).mean() - expected(share, 5)) < 0.015


def test_the_old_labels_and_their_type_are_kept():
    y = np.array([3, 1, 2, 0], dtype=np.int8)
    noisy, _ = corrupt(y, 1.0, 4, np.random.default_rng(7))
    assert y.tolist() == [3, 1, 2, 0] and noisy.dtype == np.int8 and noisy.shape == (4,)


def test_the_same_seed_gives_the_same_labels():
    a, b = (corrupt(Y, 0.5, 5, np.random.default_rng(8)) for _ in range(2))
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])

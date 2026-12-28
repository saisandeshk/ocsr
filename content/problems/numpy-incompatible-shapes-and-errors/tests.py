import itertools

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
common_shape, mean_squared_error = mod.common_shape, mod.mean_squared_error


def test_equal_shapes_and_a_length_of_one():
    assert common_shape((2, 3), (2, 3)) == (2, 3) and common_shape((2, 1), (2, 3)) == (
        2,
        3,
    )
    assert common_shape((1, 3), (2, 1)) == (2, 3)


def test_a_missing_axis_stands_on_the_left():
    assert (
        common_shape((4, 3), (3,)) == (4, 3)
        and common_shape((3,), (4, 1)) == (4, 3)
        and common_shape((4, 3), (4,)) is None
    )


def test_every_pair_of_small_shapes_agrees_with_numpy():
    shapes = [s for n in range(4) for s in itertools.product((0, 1, 2, 3), repeat=n)]
    for a, b in itertools.product(shapes, repeat=2):
        try:
            want = np.broadcast_shapes(a, b)
        except ValueError:
            want = None
        assert common_shape(a, b) == want, (a, b)


def test_a_column_against_a_row_gives_the_right_error():
    target, prediction = np.array([1.0, 2.0, 6.0]), np.array([2.0, 2.0, 4.0])
    for p, t in itertools.product(
        (prediction, prediction[:, None]), (target, target[:, None])
    ):
        got = mean_squared_error(p, t)
        assert np.isclose(got, 5 / 3) and type(got) is float


def test_a_perfect_prediction_has_no_error():
    y = np.random.default_rng(0).normal(size=20)
    assert mean_squared_error(y[:, None], y) == 0


def test_different_numbers_of_pairs_are_an_error():
    for p, t in (
        (np.ones(3), np.ones(4)),
        (np.ones((3, 1)), np.ones(1)),
        (np.ones(1), np.ones((5, 1))),
    ):
        with pytest.raises(ValueError):
            mean_squared_error(p, t)


def test_tables_and_single_numbers_are_an_error():
    good = np.ones(4)
    for bad in (
        np.ones((4, 2)),
        np.ones((1, 4)),
        np.ones((4, 1, 1)),
        np.ones((2, 2)),
        np.array(1.0),
    ):
        for p, t in ((bad, good), (good, bad), (bad, bad)):
            with pytest.raises(ValueError):
                mean_squared_error(p, t)


def test_one_pair_and_whole_numbers():
    assert mean_squared_error(np.array([[3]]), np.array([5])) == 4
    p = np.array([1, 2])
    mean_squared_error(p, np.array([0, 0]))
    assert p.tolist() == [1, 2]

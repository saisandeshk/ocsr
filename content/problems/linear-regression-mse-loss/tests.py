import numpy as np
import pytest
from _load import load_solution

mse_loss = load_solution(__file__).mse_loss

P, Y = np.array([1.0, 2.0, 3.0]), np.array([2.0, 4.0, 6.0])


def test_the_mean_is_what_you_get_if_you_say_nothing():
    # (1 + 4 + 9) / 3
    assert np.isclose(mse_loss(P, Y), 14 / 3)
    assert mse_loss(P, Y) == mse_loss(P, Y, reduction="mean")


def test_the_sum_and_all_of_them():
    assert np.isclose(mse_loss(P, Y, reduction="sum"), 14.0)
    got = mse_loss(P, Y, reduction="none")
    assert got.shape == (3,) and np.allclose(got, [1.0, 4.0, 9.0])


def test_too_much_counts_like_too_little():
    assert (
        mse_loss(np.array([5.0]), np.array([3.0]))
        == mse_loss(np.array([1.0]), np.array([3.0]))
        == 4.0
    )


def test_a_table_is_averaged_over_all_its_numbers():
    table = np.array([[1.0, 2.0, 0.0], [3.0, 4.0, 0.0]])
    assert np.isclose(mse_loss(table, np.zeros((2, 3))), 30 / 6)
    assert mse_loss(table, np.zeros((2, 3)), reduction="none").shape == (2, 3)


def test_a_column_and_a_row_do_not_go_together():
    for reduction in ("mean", "sum", "none"):
        with pytest.raises(ValueError):
            mse_loss(P[:, None], Y, reduction)
        with pytest.raises(ValueError):
            mse_loss(P, Y[:, None], reduction)


def test_a_single_target_for_all_is_refused_as_well():
    with pytest.raises(ValueError):
        mse_loss(P, np.array([2.0]))
    with pytest.raises(ValueError):
        mse_loss(np.ones((2, 3)), np.ones((1, 3)))


def test_an_unknown_reduction_is_an_error():
    with pytest.raises(ValueError):
        mse_loss(P, Y, reduction="average")


def test_the_mean_and_the_sum_are_floats():
    assert (
        type(mse_loss(P, Y)) is float and type(mse_loss(P, Y, reduction="sum")) is float
    )


def test_the_arrays_are_left_as_they_were():
    p, y = P.copy(), Y.copy()
    mse_loss(p, y, reduction="none")
    assert np.array_equal(p, P) and np.array_equal(y, Y)

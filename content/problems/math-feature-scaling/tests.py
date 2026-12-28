import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
learn_scale = _module.learn_scale
apply_scale = _module.apply_scale

X = np.array([[1.0, 10.0], [2.0, 30.0], [3.0, 20.0], [4.0, 60.0], [10.0, 50.0]])


def test_standard_is_the_mean_and_the_standard_deviation():
    shift, width = learn_scale(X)
    assert np.allclose(shift, [4, 34]) and np.allclose(
        width, [np.sqrt(10), np.sqrt(344)]
    )


def test_minmax_runs_from_0_to_1():
    got = apply_scale(X, *learn_scale(X, "minmax"))
    assert (
        np.allclose(got.min(axis=0), 0)
        and np.allclose(got.max(axis=0), 1)
        and np.isclose(got[1, 0], 1 / 9)
    )


def test_robust_is_the_median_and_the_middle_half():
    shift, width = learn_scale(X, "robust")
    assert np.allclose(shift, [3, 30]) and np.allclose(width, [2, 30])


def test_an_outlier_does_not_move_the_robust_scale():
    wild = X.copy()
    wild[4, 0] = 1e9
    assert np.allclose(learn_scale(wild, "robust")[1], learn_scale(X, "robust")[1])
    assert learn_scale(wild, "standard")[1][0] > 1e8


def test_new_rows_use_the_learned_numbers():
    shift, width = learn_scale(X, "minmax")
    assert np.allclose(apply_scale(np.array([[19.0, 0.0]]), shift, width), [[2, -0.2]])
    assert np.allclose(apply_scale(np.array([19.0, 0.0]), shift, width), [2, -0.2])


def test_columns_with_equal_values():
    same = np.column_stack([np.full(10, 0.1), np.full(10, 5.0)])
    with np.errstate(all="raise"):
        for how in ("standard", "minmax", "robust"):
            shift, width = learn_scale(same, how)
            assert np.allclose(width, 1) and np.allclose(
                apply_scale(same, shift, width), 0
            )


def test_a_middle_half_of_width_0():
    # Most values are 0, as in many columns that count something.
    x = np.array([[0.0]] * 9 + [[5.0]])
    shift, width = learn_scale(x, "robust")
    assert shift[0] == 0 and width[0] == 1


def test_an_unknown_way_is_an_error():
    with pytest.raises(ValueError):
        learn_scale(X, "mean")


def test_the_table_is_left_as_it_was():
    before = X.copy()
    apply_scale(X, *learn_scale(X, "robust"))
    assert np.array_equal(X, before)

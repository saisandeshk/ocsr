import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
standardize_columns = _module.standardize_columns


def test_one_column_by_hand():
    # The mean is 3 and the variance (4 + 0 + 4) / 3,
    # so 2 becomes 2 / sqrt(8 / 3) = sqrt(3 / 2).
    got = standardize_columns(np.array([[1.0], [3.0], [5.0]]))
    assert np.allclose(got, [[-np.sqrt(1.5)], [0.0], [np.sqrt(1.5)]])


def test_each_column_has_its_own_scale():
    got = standardize_columns(np.array([[2.0, 800.0], [3.0, 1500.0], [4.0, 2200.0]]))
    assert np.allclose(got[:, 0], got[:, 1])


def test_every_column_ends_with_mean_0_and_deviation_1():
    arr = np.random.default_rng(0).normal(
        loc=[5, -300, 0.1], scale=[2, 80, 0.01], size=(40, 3)
    )
    got = standardize_columns(arr)
    assert got.shape == (40, 3)
    assert np.allclose(got.mean(axis=0), 0)
    assert np.allclose(got.std(axis=0), 1, atol=1e-5)


def test_a_square_table_goes_by_columns_too():
    # Along the wrong axis this fits as well, and gives other numbers.
    got = standardize_columns(np.array([[0.0, 10.0], [4.0, 30.0]]))
    assert np.allclose(got, [[-1, -1], [1, 1]])


def test_a_column_of_equal_numbers_becomes_zeros():
    with np.errstate(all="raise"):
        got = standardize_columns(np.array([[5.0, 1.0], [5.0, 2.0], [5.0, 3.0]]))
    assert np.allclose(got[:, 0], 0)
    assert np.allclose(got[:, 1], [-np.sqrt(1.5), 0, np.sqrt(1.5)])


def test_a_single_row_becomes_zeros():
    assert np.allclose(standardize_columns(np.array([[7.0, -2.0, 0.0]])), [[0, 0, 0]])


def test_eps_is_added_to_the_deviation():
    # The deviation of -1 and 1 is 1, and with eps = 1 the divisor is 2.
    assert np.allclose(
        standardize_columns(np.array([[-1.0], [1.0]]), eps=1.0), [[-0.5], [0.5]]
    )


def test_whole_numbers_work_and_stay_as_they_were():
    arr = np.array([[1, 10], [3, 30]])
    assert np.allclose(standardize_columns(arr), [[-1, -1], [1, 1]])
    assert np.array_equal(arr, [[1, 10], [3, 30]])


def test_there_is_no_loop():
    nodes = list(ast.walk(ast.parse(Path(_module.__file__).read_text())))
    loops = (
        ast.For,
        ast.While,
        ast.ListComp,
        ast.GeneratorExp,
        ast.SetComp,
        ast.DictComp,
    )
    assert not any(isinstance(n, loops) for n in nodes), "let broadcasting do the loop"
    hidden = {n.attr for n in nodes if isinstance(n, ast.Attribute)} & {
        "vectorize",
        "apply_along_axis",
    }
    assert not hidden, f"{' and '.join(sorted(hidden))} is a loop as well"

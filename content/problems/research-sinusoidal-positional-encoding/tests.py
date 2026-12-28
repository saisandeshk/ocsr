import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
sinusoidal_positional_encoding, shift_matrix = (
    _module.sinusoidal_positional_encoding,
    _module.shift_matrix,
)


def test_the_first_position_is_zeros_and_ones():
    assert np.allclose(sinusoidal_positional_encoding(1, 6), [[0, 1, 0, 1, 0, 1]])


def test_two_speeds_by_hand():
    # For d = 4 the speeds are 1 and 10000 ** (-2 / 4) = 0.01.
    pe = sinusoidal_positional_encoding(4, 4)
    assert pe.shape == (4, 4)
    assert np.allclose(pe[3], [np.sin(3), np.cos(3), np.sin(0.03), np.cos(0.03)])


def test_every_speed_of_a_longer_vector():
    pe = sinusoidal_positional_encoding(50, 16)
    for t in (1, 7, 49):
        for i in range(8):
            assert np.isclose(pe[t, 2 * i], np.sin(t / 10000 ** (2 * i / 16)))
            assert np.isclose(pe[t, 2 * i + 1], np.cos(t / 10000 ** (2 * i / 16)))


def test_a_longer_table_begins_like_a_short_one():
    assert np.allclose(
        sinusoidal_positional_encoding(20, 8)[:5], sinusoidal_positional_encoding(5, 8)
    )


def test_one_step_from_the_first_position():
    # Row 0 is [0, 1], so the second row of the matrix is row 1: [sin 1, cos 1].
    M = shift_matrix(1, 2)
    assert np.allclose(M, [[np.cos(1), -np.sin(1)], [np.sin(1), np.cos(1)]])


def test_the_same_matrix_moves_every_position():
    pe = sinusoidal_positional_encoding(40, 10)
    for k in (1, 3, 17):
        M = shift_matrix(k, 10)
        assert M.shape == (10, 10)
        assert np.allclose(pe[:-k] @ M, pe[k:])


def test_a_step_back_undoes_a_step():
    pe = sinusoidal_positional_encoding(20, 6)
    assert np.allclose(pe[5:] @ shift_matrix(-5, 6), pe[:-5])
    assert np.allclose(shift_matrix(5, 6) @ shift_matrix(-5, 6), np.eye(6))


def test_no_step_changes_nothing():
    assert np.allclose(shift_matrix(0, 8), np.eye(8))


def test_the_speeds_do_not_mix():
    # Only the small squares along the diagonal hold something.
    outside = np.kron(np.eye(4), np.ones((2, 2))) == 0
    assert np.all(shift_matrix(3, 8)[outside] == 0)


def test_there_is_no_loop_over_positions_or_speeds():
    tree = ast.parse(inspect.getsource(_module))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "fill the table at once"
    )

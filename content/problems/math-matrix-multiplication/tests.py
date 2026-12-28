import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
matmul_from_scratch = _module.matmul_from_scratch
one_map = _module.one_map


def some(*shapes, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=s) for s in shapes]


def test_a_small_product_by_hand():
    a, b = np.array([[1, 2], [3, 4]]), np.array([[5, 6], [7, 8]])
    assert matmul_from_scratch(a, b).tolist() == [[19, 22], [43, 50]]


def test_the_outer_lengths_are_left():
    a, b = some((2, 3), (3, 4))
    assert matmul_from_scratch(a, b).shape == (2, 4)


def test_agrees_with_numpy_for_many_shapes():
    for M, K, N in ((2, 3, 4), (4, 1, 3), (1, 5, 1), (3, 3, 3)):
        a, b = some((M, K), (K, N), seed=M)
        assert np.allclose(matmul_from_scratch(a, b), a @ b), (M, K, N)


def test_shapes_that_do_not_fit():
    for left, right in (((2, 3), (2, 3)), ((2, 1), (3, 2)), ((2, 3), (1, 2))):
        with pytest.raises(ValueError):
            matmul_from_scratch(np.ones(left), np.ones(right))


def test_whole_numbers_stay_whole():
    got = matmul_from_scratch(np.array([[2, 0], [1, 1]]), np.array([[1, 5], [0, 3]]))
    assert np.issubdtype(got.dtype, np.integer)
    mixed = matmul_from_scratch(
        np.array([[2, 0], [1, 1]]), np.array([[0.5, 1], [0, 1]])
    )
    assert np.allclose(mixed, [[1, 2], [0.5, 2]])


def test_the_first_of_the_list_is_applied_first():
    turn, stretch = np.array([[0, -1], [1, 0]]), np.array([[3, 0], [0, 1]])
    assert one_map([turn, stretch]).tolist() == [[0, -3], [1, 0]]
    assert one_map([stretch, turn]).tolist() == [[0, -1], [3, 0]]


def test_one_matrix_does_the_same_as_all_steps():
    maps = some((4, 2), (3, 4), (5, 3), (2, 5), seed=1)
    x = np.array([0.3, -1.2])
    want = x
    for m in maps:
        want = m @ want
    assert np.allclose(one_map(maps) @ x, want)


def test_a_single_step_is_the_matrix_itself():
    (m,) = some((2, 3))
    assert np.allclose(one_map([m]), m)


def test_nothing_that_was_passed_in_is_changed():
    maps = some((2, 2), (2, 2))
    before = [m.copy() for m in maps]
    one_map(maps)
    matmul_from_scratch(*maps)
    assert len(maps) == 2 and all(np.array_equal(m, b) for m, b in zip(maps, before))

import tracemalloc

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
householder_vector = _module.householder_vector
householder_matrix = _module.householder_matrix
apply_householder = _module.apply_householder


def some(*shape, seed=0):
    return np.random.default_rng(seed).normal(size=shape)


def test_a_vector_in_the_plane_by_hand():
    v = householder_vector(np.array([3.0, 4.0]))
    assert np.allclose(v, [8, 4])
    assert np.allclose(householder_matrix(v), [[-0.6, -0.8], [-0.8, 0.6]])


def test_only_the_first_entry_is_left():
    for n in (1, 2, 5, 9):
        x = some(n, seed=n)
        got = apply_householder(householder_vector(x), x)
        want = np.zeros(n)
        want[0] = -np.sign(x[0]) * np.linalg.norm(x)
        assert np.allclose(got, want), n


def test_a_zero_at_the_beginning_counts_as_positive():
    x = np.array([0.0, 3.0, -4.0])
    assert np.allclose(householder_vector(x), [5, 3, -4])
    assert np.allclose(apply_householder(householder_vector(x), x), [-5, 0, 0])


def test_a_vector_that_is_nearly_on_the_axis():
    x = np.array([1.0, 1e-9])
    got = apply_householder(householder_vector(x), x)
    assert np.isclose(got[0], -1) and abs(got[1]) < 1e-16


def test_the_matrix_is_its_own_inverse_and_symmetric():
    H = householder_matrix(some(5, seed=1))
    assert (
        np.allclose(H @ H, np.eye(5))
        and np.allclose(H, H.T)
        and np.isclose(np.linalg.det(H), -1)
    )


def test_a_vector_or_a_matrix_with_any_number_of_columns():
    v = some(4, seed=2)
    for a in (some(4), some(4, 1), some(4, 3), some(4, 4), some(4, 7)):
        got = apply_householder(v, a)
        assert got.shape == a.shape and np.allclose(got, householder_matrix(v) @ a), (
            a.shape
        )


def test_the_mirror_of_the_zero_vector_changes_nothing():
    zero, a = np.zeros(3), some(3, 2)
    assert np.array_equal(householder_vector(zero), zero)
    assert np.array_equal(householder_matrix(zero), np.eye(3))
    got = apply_householder(zero, a)
    assert np.array_equal(got, a) and not np.shares_memory(got, a)


def test_no_square_matrix_is_built():
    v, a = some(1500), some(1500, 2)
    tracemalloc.start()
    apply_householder(v, a)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 2_000_000  # the matrix alone takes 18,000,000 bytes


def test_whole_numbers_and_unchanged_inputs():
    x, a = np.array([-3, 4]), np.array([1, 2])
    v = householder_vector(x)
    assert np.allclose(v, [-8, 4])
    before = v.copy()
    apply_householder(v, a)
    assert x.tolist() == [-3, 4] and a.tolist() == [1, 2] and np.array_equal(v, before)

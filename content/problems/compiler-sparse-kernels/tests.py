import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
to_csr, times, most_stored = mod.to_csr, mod.times, mod.most_stored


def lists(csr):
    return [np.asarray(a).tolist() for a in csr]


def random_matrix(rng, rows, columns, share):
    return rng.normal(size=(rows, columns)) * (rng.random((rows, columns)) < share)


def test_the_three_arrays_of_a_small_matrix():
    A = np.array([[0, 5.0, 0], [7.0, 0, -1.0]])
    assert lists(to_csr(A)) == [[5, 7, -1], [1, 0, 2], [0, 1, 3]]


def test_empty_rows_begin_and_end_at_the_same_place():
    A = np.array([[0, 0], [0, 4.0], [0, 0], [0, 0]])
    assert lists(to_csr(A)) == [[4], [1], [0, 0, 1, 1, 1]]


def test_a_matrix_of_zeros_stores_nothing():
    csr = to_csr(np.zeros((3, 4)))
    assert lists(csr) == [[], [], [0, 0, 0, 0]] and times(csr, np.ones(4)).tolist() == [
        0,
        0,
        0,
    ]


def test_the_product_agrees_with_the_full_one():
    rng = np.random.default_rng(0)
    for rows, columns, share in ((6, 9, 0.3), (9, 6, 0.1), (1, 5, 0.5), (40, 3, 0.05)):
        A, x = random_matrix(rng, rows, columns, share), rng.normal(size=columns)
        got = times(to_csr(A), x)
        assert got.shape == (rows,)
        np.testing.assert_allclose(got, A @ x, atol=1e-12)


def test_empty_rows_give_zero_and_not_their_neighbor():
    A = np.array([[0, 0], [2.0, 3.0], [0, 0], [0, 5.0], [0, 0]])
    assert times(to_csr(A), np.array([1.0, 1.0])).tolist() == [0, 5, 0, 5, 0]


def test_small_rows_beside_huge_ones_keep_their_digits():
    A = np.array([[1e18, 1e18], [0.25, 0.5]])
    assert times(to_csr(A), np.array([1.0, 1.0]))[1] == 0.75


def test_when_it_pays():
    # 100 by 100: 40,000 bytes, against 8 for each value and 404 for the starts.
    assert most_stored(100, 100, slower=5) == (4949, 2000)
    rows, columns, k = 30, 50, most_stored(30, 50, 7)[0]
    assert 8 * k + 4 * (rows + 1) <= 4 * rows * columns < 8 * (k + 1) + 4 * (rows + 1)
    # 1,500 products in full, and 7 * 214 = 1,498.
    assert most_stored(30, 50, 7)[1] == 214


def test_a_million_rows_are_multiplied_at_once():
    rng = np.random.default_rng(1)
    rows, stored = 1_000_000, 200_000
    starts = np.concatenate(
        [[0], np.sort(rng.integers(0, stored + 1, rows - 1)), [stored]]
    )
    csr = (np.ones(stored), rng.integers(0, 50, stored), starts)
    begin = time.thread_time()
    result = times(csr, np.ones(50))
    assert time.thread_time() - begin < 1
    np.testing.assert_allclose(result, np.diff(starts))

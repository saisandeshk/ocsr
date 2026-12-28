import numpy as np

from _load import load_solution

compress = load_solution(__file__).compress


def with_values(values, M, N, seed=0):
    rng = np.random.default_rng(seed)
    U = np.linalg.qr(rng.normal(size=(M, len(values))))[0]
    V = np.linalg.qr(rng.normal(size=(N, len(values))))[0]
    return U * np.array(values, float) @ V.T


def test_a_single_layer_is_enough_for_a_product_of_two_vectors():
    A = np.outer([1.0, 2.0, 3.0], [4.0, 0.0, -1.0, 2.0])
    k, B = compress(A, 0.9999)
    assert k == 1 and isinstance(k, int) and np.allclose(B, A)


def test_the_smallest_number_that_is_enough():
    # The squares are 16, 4, 4 and 1, so the shares are 0.64, 0.8, 0.96 and 1.
    A = with_values([4, 2, 2, 1], 6, 5)
    assert [compress(A, keep)[0] for keep in (0.1, 0.63, 0.65, 0.79, 0.81, 0.97)] == [
        1,
        1,
        2,
        2,
        3,
        4,
    ]


def test_a_share_that_is_met_exactly():
    A = with_values([4, 2, 2, 1], 6, 5, seed=1)
    assert [compress(A, keep)[0] for keep in (0.64, 0.8, 0.96, 1.0)] == [1, 2, 3, 4]


def test_the_error_is_what_was_left_out():
    A = with_values([5, 3, 2, 1], 8, 6, seed=2)
    k, B = compress(A, 0.8)
    assert k == 2 and B.shape == (8, 6)
    assert np.isclose(np.sum((A - B) ** 2), 4 + 1)
    assert np.isclose(np.linalg.norm(A - B, 2), 2)


def test_everything_is_kept_if_one_asks_for_it():
    for M, N in ((4, 7), (7, 4), (1, 5)):
        A = np.random.default_rng(M).normal(size=(M, N))
        k, B = compress(A, 1.0)
        assert k == min(M, N) and np.allclose(B, A), (M, N)


def test_the_size_of_the_numbers_plays_no_part():
    A = with_values([4, 2, 2, 1], 6, 5, seed=3)
    assert compress(1000 * A, 0.7)[0] == compress(A / 1000, 0.7)[0] == 2


def test_the_picture_stays_as_it_was():
    A = np.arange(12.0).reshape(3, 4)
    compress(A, 0.5)
    assert np.array_equal(A, np.arange(12.0).reshape(3, 4))

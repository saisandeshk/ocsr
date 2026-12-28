import numpy as np

from _load import load_solution

layer_norm_forward = load_solution(__file__).layer_norm_forward


def _plain(x, eps=1e-5):
    d = x.shape[-1]
    return layer_norm_forward(x, np.ones(d), np.zeros(d), eps)


def test_one_vector_by_hand():
    # The mean is 4 and the variance (9 + 1 + 1 + 9) / 4 = 5.
    got = _plain(np.array([1.0, 3.0, 5.0, 7.0]), eps=0)
    assert np.allclose(got, np.array([-3, -1, 1, 3]) / np.sqrt(5))


def test_size_and_middle_are_applied_afterwards():
    got = layer_norm_forward(
        np.array([[2.0, 4.0]]), np.array([10.0, 0.5]), np.array([1.0, 2.0]), eps=0
    )
    assert np.allclose(got, [[-9, 2.5]])  # the normalized vector is [-1, 1]


def test_every_vector_has_mean_zero_and_variance_one():
    x = np.random.default_rng(0).normal(5, 3, size=(2, 5, 64))
    got = _plain(x)
    assert got.shape == (2, 5, 64)
    assert np.allclose(got.mean(axis=-1), 0)
    assert np.allclose(got.var(axis=-1), 1, atol=1e-4)


def test_a_square_array_goes_along_the_last_axis():
    x = np.random.default_rng(1).normal(size=(4, 4)) * np.array(
        [[1.0], [10.0], [100.0], [1000.0]]
    )
    got = _plain(x)
    for row, result in zip(x, got):
        assert np.allclose(result, _plain(row))


def test_the_other_words_do_not_matter():
    x = np.random.default_rng(2).normal(size=(3, 6, 8))
    want = _plain(x)[1, 2]
    x[0], x[2], x[1, 3:] = 100, -5, 7
    assert np.allclose(_plain(x)[1, 2], want)


def test_larger_and_shifted_vectors_give_the_same():
    x = np.random.default_rng(3).normal(size=(5, 32))
    assert np.allclose(_plain(1000 * x + 77, eps=0), _plain(x, eps=0))


def test_equal_numbers_give_beta():
    beta = np.array([1.0, 2.0, 3.0])
    with np.errstate(divide="raise", invalid="raise"):
        got = layer_norm_forward(np.full((2, 3), 0.5), np.full(3, 9.0), beta)
    assert np.allclose(got, [beta, beta])


def test_epsilon_is_added_to_the_variance():
    # The variance is 1, and 1 + 3 has the root 2.
    # Added after the root it would give a quarter.
    assert np.allclose(_plain(np.array([-1.0, 1.0]), eps=3), [-0.5, 0.5])


def test_the_array_stays_as_it_was():
    x = np.array([[1.0, 2.0], [3.0, 5.0]])
    _plain(x)
    assert np.array_equal(x, [[1, 2], [3, 5]])

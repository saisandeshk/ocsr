import numpy as np

from _load import load_solution

rmsnorm_forward = load_solution(__file__).rmsnorm_forward


def test_one_vector_by_hand():
    # The squares are 1, 1, 9 and 25, their mean is 9, and its root 3.
    got = rmsnorm_forward(
        np.array([1.0, -1.0, 3.0, 5.0]), np.array([3.0, 3.0, 1.0, 6.0]), eps=0
    )
    assert np.allclose(got, [1, -1, 1, 10])


def test_each_vector_has_a_size_of_its_own():
    x = np.random.default_rng(0).normal(size=(4, 4)) * np.array(
        [[1.0], [10.0], [100.0], [1000.0]]
    )
    got = rmsnorm_forward(x, np.ones(4))
    assert np.allclose((got**2).mean(axis=-1), 1)


def test_any_number_of_axes_before_the_last():
    x = np.random.default_rng(1).normal(size=(2, 3, 5))
    gamma = np.arange(1.0, 6.0)
    got = rmsnorm_forward(x, gamma)
    assert got.shape == (2, 3, 5)
    assert np.allclose(got[1, 2], rmsnorm_forward(x[1, 2], gamma))


def test_the_mean_is_not_subtracted():
    # All numbers are 5, so each is divided by 5. Layer norm would give zeros.
    assert np.allclose(rmsnorm_forward(np.full(8, 5.0), np.ones(8)), 1)


def test_a_vector_of_zeros_stays_zero():
    with np.errstate(divide="raise", invalid="raise"):
        assert np.array_equal(
            rmsnorm_forward(np.zeros((2, 3)), np.ones(3)), np.zeros((2, 3))
        )


def test_epsilon_is_added_to_the_mean_square():
    # The mean square is 1, and 1 + 3 has the root 2.
    assert np.allclose(
        rmsnorm_forward(np.array([-1.0, 1.0]), np.ones(2), eps=3), [-0.5, 0.5]
    )


def test_large_numbers_in_half_precision():
    # 300 ** 2 does not fit into float16. The mean square of 300 and 400 is 125000.
    x = np.array([[300, 400], [3, 4]], dtype=np.float16)
    with np.errstate(over="raise", invalid="raise"):
        got = rmsnorm_forward(x, np.ones(2, dtype=np.float16))
    want = np.array([3, 4]) / np.sqrt(12.5)
    assert np.allclose(got, [want, want], atol=1e-3)


def test_the_result_has_the_type_of_x():
    for dtype in (np.float16, np.float32, np.float64):
        for gamma in (np.ones(3, dtype=dtype), np.ones(3)):
            assert rmsnorm_forward(np.ones((2, 3), dtype=dtype), gamma).dtype == dtype


def test_double_precision_keeps_its_digits():
    got = rmsnorm_forward(np.array([1.0, 2.0, 3.0]), np.ones(3), eps=0)
    assert np.allclose(got, np.array([1, 2, 3]) / np.sqrt(14 / 3), rtol=1e-14)


def test_the_array_stays_as_it_was():
    x = np.array([[1.0, 2.0], [3.0, 5.0]])
    rmsnorm_forward(x, np.full(2, 2.0))
    assert np.array_equal(x, [[1, 2], [3, 5]])

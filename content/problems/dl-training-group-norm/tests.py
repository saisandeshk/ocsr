import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
group_norm = _module.group_norm


def plain(x, num_groups, eps=1e-5):
    """Without scale and shift."""
    return group_norm(x, num_groups, np.ones(x.shape[1]), np.zeros(x.shape[1]), eps)


def test_two_groups_by_hand():
    # The first group has mean 2 and variance 1, the second mean 20 and variance 100.
    got = plain(np.array([[1.0, 3.0, 10.0, 30.0]]), 2, eps=0.0)
    assert np.allclose(got, [[-1, 1, -1, 1]])


def test_the_variance_divides_by_the_number_of_elements():
    # Mean 2, and the squared distances 1, 1, 1, 9 have the mean 3.
    got = plain(np.array([[1.0, 1.0, 1.0, 5.0]]), 1, eps=0.0)
    assert np.allclose(got, np.array([[-1, -1, -1, 3]]) / np.sqrt(3))


def test_eps_stands_inside_the_root():
    # Variance 1 and eps 3: the root of 4 is 2.
    assert np.allclose(plain(np.array([[1.0, 3.0]]), 1, eps=3.0), [[-0.5, 0.5]])


def test_a_group_takes_its_positions_together():
    x = np.random.default_rng(0).normal(3.0, 5.0, size=(2, 6, 4, 5))
    got = plain(x, 3, eps=0.0)
    assert got.shape == x.shape
    for i in range(2):
        for start in (0, 2, 4):
            block = x[i, start : start + 2]
            assert np.allclose(
                got[i, start : start + 2], (block - block.mean()) / block.std()
            )


def test_every_channel_has_its_own_scale_and_shift():
    x = np.random.default_rng(1).normal(
        size=(3, 4, 2, 4)
    )  # as wide as there are channels: the axes must not be mixed up
    gamma, beta = np.array([1.0, 2.0, 3.0, 4.0]), np.array([0.0, 10.0, 20.0, 30.0])
    got, base = group_norm(x, 2, gamma, beta), plain(x, 2)
    for c in range(4):
        assert np.allclose(got[:, c], gamma[c] * base[:, c] + beta[c])


def test_an_image_does_not_depend_on_its_batch():
    x = np.random.default_rng(2).normal(size=(5, 4, 3, 3))
    together = plain(x, 2)
    for i in range(5):
        assert np.allclose(together[i : i + 1], plain(x[i : i + 1], 2))


def test_any_number_of_axes_after_the_channels():
    x = np.random.default_rng(3).normal(size=(2, 4, 24))
    want = plain(x, 2)
    assert np.allclose(plain(x.reshape(2, 4, 2, 3, 4), 2).reshape(2, 4, 24), want)
    assert np.allclose(plain(np.array([[0.0, 4.0]]), 1, eps=0.0), [[-1, 1]])


def test_equal_numbers_become_the_shift():
    # The variance is 0, and eps keeps the division from failing.
    with np.errstate(divide="raise", invalid="raise"):
        got = group_norm(
            np.full((1, 4, 2), 7.0), 2, np.ones(4), np.array([1.0, 2.0, 3.0, 4.0])
        )
    assert np.allclose(got, [[[1, 1], [2, 2], [3, 3], [4, 4]]])


def test_groups_that_do_not_divide_the_channels_are_refused():
    # 6 channels with 2 numbers each are 12 numbers,
    # which reshape divides into 4 rows without a word.
    for shape in ((1, 6), (1, 6, 2)):
        with pytest.raises(ValueError):
            group_norm(np.ones(shape), 4, np.ones(6), np.zeros(6))


@pytest.mark.parametrize(
    "gamma, beta", [((3,), (4,)), ((4,), (1,)), ((2, 2), (4,)), ((4,), (1, 4))]
)
def test_other_shapes_of_gamma_and_beta_are_refused(gamma, beta):
    with pytest.raises(ValueError):
        group_norm(np.ones((1, 4)), 2, np.ones(gamma), np.zeros(beta))


def test_the_array_stays_as_it_was():
    x = np.array([[1.0, 3.0, 10.0, 30.0]])
    plain(x, 2)
    assert np.array_equal(x, [[1, 3, 10, 30]])

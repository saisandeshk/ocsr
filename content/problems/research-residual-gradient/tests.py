import numpy as np
import pytest
from solution import expected_sizes, scale_for, sizes

rng = np.random.default_rng(0)


def test_one_block_by_hand():
    # The size of (3, 4) is 5 / sqrt 2. Brought to size 1 and turned, it is added.
    x, turn = np.array([3.0, 4.0]), np.array([[0.0, -1.0], [1.0, 0.0]])
    got = sizes(x, turn[None], 2.0)
    unit = x / (5 / 2**0.5)
    after = x + 2 * np.array([-unit[1], unit[0]])
    np.testing.assert_allclose(got, [5 / 2**0.5, np.sqrt(np.mean(after**2))])
    # A block that hands on what it gets adds its size of 1 in the same direction.
    got = sizes(x, np.eye(2)[None], 1.0)
    np.testing.assert_allclose(got, [5 / 2**0.5, 5 / 2**0.5 + 1])


def test_blocks_come_in_their_order():
    a, b = rng.normal(size=(2, 3, 3))
    x = rng.normal(size=3)
    assert (
        abs(sizes(x, np.array([a, b]), 1.0)[-1] - sizes(x, np.array([b, a]), 1.0)[-1])
        > 1e-6
    )


def test_the_matrix_stands_on_the_left_of_the_vector():
    W = np.array([[[0.0, 1.0], [0.0, 0.0]]])
    # The second number goes to the first place
    np.testing.assert_allclose(
        sizes(np.array([0.0, 2.0]), W, 1.0)[1], np.sqrt((2 + 4) / 2)
    )


def test_a_scale_of_zero_leaves_the_vector_alone():
    x = rng.normal(size=5)
    got = sizes(x, rng.normal(size=(3, 5, 5)), 0.0)
    np.testing.assert_allclose(got, np.sqrt(np.mean(x**2)))
    np.testing.assert_allclose(expected_sizes(4, 0.0), np.ones(5))


def test_the_expected_size_grows_like_a_root():
    np.testing.assert_allclose(expected_sizes(8, 1.0), np.sqrt(np.arange(1, 10)))
    np.testing.assert_allclose(expected_sizes(3, 2.0), np.sqrt([1, 5, 9, 13]))


def test_real_networks_come_close_to_it():
    d, L = 600, 20
    x = rng.normal(size=d)
    x /= np.sqrt(np.mean(x**2))
    for scale in (0.3, 1.0):
        got = sizes(x, rng.normal(0, d**-0.5, size=(L, d, d)), scale)
        np.testing.assert_allclose(got, expected_sizes(L, scale), rtol=0.08)


def test_the_scale_gives_the_growth_that_was_asked_for():
    assert scale_for(100, 2**0.5) == pytest.approx(0.1)
    for blocks, growth in ((1, 3.0), (12, 1.1), (48, 2.0)):
        assert expected_sizes(blocks, scale_for(blocks, growth))[-1] == pytest.approx(
            growth
        )


def test_the_vector_is_not_changed():
    x = rng.normal(size=4)
    before = x.copy()
    sizes(x, rng.normal(size=(2, 4, 4)), 1.0)
    np.testing.assert_array_equal(x, before)

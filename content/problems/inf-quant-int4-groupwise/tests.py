import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
squeeze, unpack = mod.squeeze, mod.unpack


def test_two_weights_share_a_byte():
    packed, scales = squeeze(np.array([[7.0, -7.0]]), size=2)
    # 7 + 8 = 15 below, and -7 + 8 = 1 above.
    assert (
        packed.dtype == np.uint8
        and packed.tolist() == [[15 + 16]]
        and np.allclose(scales, [[1]])
    )


def test_the_order_in_the_bytes():
    packed, _ = squeeze(np.array([[1.0, 2.0, 3.0, 7.0]]), size=4)
    assert packed.tolist() == [[9 + 16 * 10, 11 + 16 * 15]]


def test_the_shapes_of_both_results():
    packed, scales = squeeze(np.random.default_rng(0).normal(size=(3, 24)), size=8)
    assert (
        packed.shape == (3, 12)
        and scales.shape == (3, 3)
        and unpack(packed, scales).shape == (3, 24)
    )


def test_whole_numbers_come_back_exactly():
    rng = np.random.default_rng(1)
    q = rng.integers(-7, 8, (4, 32)).astype(float)
    q[:, ::8] = 7  # so that every group reaches its limit
    scale = np.repeat(rng.uniform(0.1, 9, (4, 4)), 8, axis=1)
    assert np.allclose(unpack(*squeeze(q * scale, size=8)), q * scale)


def test_no_weight_is_off_by_more_than_half_a_step():
    W = np.random.default_rng(2).normal(size=(5, 64))
    packed, scales = squeeze(W, size=16)
    assert np.all(
        np.abs(unpack(packed, scales) - W) <= np.repeat(scales, 16, axis=1) / 2 + 1e-12
    )


def test_a_large_weight_spoils_only_its_own_group():
    W = np.random.default_rng(3).normal(size=(1, 32))
    wild = W.copy()
    wild[0, 9] = 1000
    a, b = unpack(*squeeze(W, size=8)), unpack(*squeeze(wild, size=8))
    assert np.array_equal(a[0, :8], b[0, :8]) and np.array_equal(a[0, 16:], b[0, 16:])
    assert np.count_nonzero(b[0, 8:16]) == 1


def test_groups_of_zeros_stay_zero():
    W = np.array([[0.0, 0.0, 3.0, -1.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        packed, scales = squeeze(W, size=2)
        got = unpack(packed, scales)
    assert scales[0, 0] == 0 and got[0, :3].tolist() == [0, 0, 3]


def test_smaller_groups_are_more_exact():
    W = np.random.default_rng(4).standard_t(3, size=(8, 256))
    errors = [np.mean((unpack(*squeeze(W, size)) - W) ** 2) for size in (8, 32, 256)]
    assert errors[0] < errors[1] < errors[2]


def test_the_weights_are_not_changed():
    W = np.array([[1.0, -2.0]])
    squeeze(W, 2)
    assert W.tolist() == [[1, -2]]

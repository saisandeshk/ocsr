import warnings

import numpy as np
from solution import nf4_dequantize, nf4_levels, nf4_quantize

# The table that the library bitsandbytes uses on the graphics card.
KNOWN = [
    -1.0,
    -0.6961928,
    -0.5250730,
    -0.3949175,
    -0.2844414,
    -0.1847734,
    -0.0910500,
    0.0,
]
KNOWN += [
    0.0795803,
    0.1609302,
    0.2461123,
    0.3379152,
    0.4407098,
    0.5626170,
    0.7229568,
    1.0,
]


def test_the_levels_are_those_that_everybody_uses():
    levels = nf4_levels()
    assert np.asarray(levels).shape == (16,)
    np.testing.assert_allclose(levels, KNOWN, atol=1e-5)


def test_seven_levels_lie_below_zero_and_eight_above():
    levels = np.asarray(nf4_levels())
    assert ((levels < 0).sum(), (levels == 0).sum(), (levels > 0).sum()) == (7, 1, 8)


def test_each_weight_gets_the_nearest_level():
    codes, scales = nf4_quantize(np.array([2.0, -0.05, 0.4, -2.0, 1.2, 0.0]), block=6)
    np.testing.assert_allclose(scales, [2.0])
    assert codes.tolist() == [15, 7, 9, 0, 13, 7]
    assert codes.dtype == np.uint8


def test_every_block_has_a_scale_of_its_own():
    w = np.array([0.001, -0.0005, 0.0002, 100.0, 50.0, -80.0])
    codes, scales = nf4_quantize(w, block=3)
    np.testing.assert_allclose(scales, [0.001, 100.0])
    back = nf4_dequantize(codes, scales, block=3)
    assert np.abs(back[:3] - w[:3]).max() < 0.0002


def test_weights_on_a_level_come_back_exactly():
    w = 3.5 * np.asarray(nf4_levels())
    codes, scales = nf4_quantize(w, block=16)
    assert codes.tolist() == list(range(16))
    np.testing.assert_allclose(nf4_dequantize(codes, scales, 16), w, atol=1e-12)


def test_a_block_of_zeros_stays_zero_without_a_warning():
    w = np.array([0.0, 0.0, 1.0, -1.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        codes, scales = nf4_quantize(w, block=2)
    np.testing.assert_array_equal(nf4_dequantize(codes, scales, 2), w)
    assert scales[0] == 0


def test_the_largest_negative_weight_sets_the_scale_too():
    codes, scales = nf4_quantize(np.array([0.5, -4.0]), block=2)
    np.testing.assert_allclose(scales, [4.0])
    assert codes[0] == 9 and codes[1] == 0


def test_a_bell_is_kept_better_than_by_even_steps():
    w = np.random.default_rng(3).normal(size=256 * 40)
    codes, scales = nf4_quantize(w, block=256)
    error = np.mean((nf4_dequantize(codes, scales, 256) - w) ** 2)
    wide = np.abs(w).reshape(-1, 256).max(axis=1, keepdims=True)
    even = (np.round(w.reshape(-1, 256) / wide * 7) / 7 * wide).ravel()
    assert error < 0.75 * np.mean((even - w) ** 2)


def test_the_weights_are_not_changed():
    w = np.random.default_rng(0).normal(size=12)
    before = w.copy()
    nf4_quantize(w, block=4)
    np.testing.assert_array_equal(w, before)

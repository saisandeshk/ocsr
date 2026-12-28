import numpy as np

from _load import load_solution

_module = load_solution(__file__)
cast_to_dtype = _module.cast_to_dtype
detect_underflow, detect_overflow = _module.detect_underflow, _module.detect_overflow


def _f32(*numbers):
    return np.array(numbers, dtype=np.float32)


def test_numbers_with_few_digits_stay():
    x = _f32(0, 1, -2.5, 0.375, 256, -96)
    for dtype in ("float16", "bfloat16", "float32"):
        assert np.array_equal(cast_to_dtype(x, dtype), x)


def test_the_types_of_the_results():
    x = _f32(1, 2)
    assert cast_to_dtype(x, "float16").dtype == np.float16
    assert cast_to_dtype(x, "float32").dtype == np.float32
    assert cast_to_dtype(x, "bfloat16").dtype == np.float32


def test_the_nearest_number_and_not_the_next_lower():
    # From 1 to 2 the steps are 1/128. Both numbers lie between 1 and 1 + 1/128.
    step = 1 / 128
    got = cast_to_dtype(
        _f32(1 + 0.4 * step, 1 + 0.6 * step, -1 - 0.6 * step), "bfloat16"
    )
    assert np.array_equal(got, _f32(1, 1 + step, -1 - step))
    # 0.1 in float32 is 0x3DCCCCCD. The nearest one is 0x3DCD0000, which is 205 / 2048.
    assert cast_to_dtype(_f32(0.1), "bfloat16")[0] == 205 / 2048


def test_a_tie_goes_to_the_even_neighbor():
    # From 256 on there are only even numbers: 256, 258, 260,
    # ... Every other one ends with a bit 0.
    got = cast_to_dtype(_f32(257, 259, 261, 263, -257, -259), "bfloat16")
    assert np.array_equal(got, _f32(256, 260, 260, 264, -256, -260))


def test_rounding_may_reach_the_next_power_of_two():
    assert cast_to_dtype(_f32(1.999), "bfloat16")[0] == 2
    # The largest float32 lies closer to 2 ** 128 than to the largest bfloat16.
    assert np.isinf(cast_to_dtype(np.array([np.finfo(np.float32).max]), "bfloat16")[0])


def test_the_range_of_both():
    x = _f32(70_000, -70_000, 1e-8, 1e30, 1e-30, 0)
    with np.errstate(over="raise", invalid="raise"):
        half, brain = cast_to_dtype(x, "float16"), cast_to_dtype(x, "bfloat16")
    assert np.array_equal(half, [np.inf, -np.inf, 0, np.inf, 0, 0])
    assert np.allclose(brain, x, rtol=1 / 256, atol=0)


def test_infinite_numbers_and_nan_stay():
    x = _f32(np.inf, -np.inf, np.nan)
    x = np.append(
        x, np.array([0x7F800001], dtype=np.uint32).view(np.float32)
    )  # a nan with one small digit
    got = cast_to_dtype(x, "bfloat16")
    assert np.array_equal(got[:2], [np.inf, -np.inf])
    assert np.all(np.isnan(got[2:]))


def test_what_got_lost():
    x = _f32(1e-8, 0, 70_000, -1e-9, 1)
    casted = cast_to_dtype(x, "float16")
    assert detect_underflow(x, casted).tolist() == [True, False, False, True, False]
    assert detect_overflow(casted).tolist() == [False, False, True, False, False]
    brain = cast_to_dtype(x, "bfloat16")
    assert not detect_underflow(x, brain).any() and not detect_overflow(brain).any()


def test_a_matrix_keeps_its_shape_and_its_numbers():
    x = np.random.default_rng(0).normal(size=(3, 5)).astype(np.float32)
    before = x.copy()
    got = cast_to_dtype(x, "bfloat16")
    assert got.shape == (3, 5)
    assert np.allclose(got, x, rtol=1 / 256, atol=0) and not np.array_equal(got, x)
    assert np.array_equal(x, before)

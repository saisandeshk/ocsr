import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
compute_scale_zero_point = _module.compute_scale_zero_point
quantize = _module.quantize


def back(q, scale, zero_point):
    return scale * (q.astype(float) - zero_point)


def test_numbers_on_one_side_get_all_steps():
    q, scale, zero = quantize(np.array([0.0, 25.5, 10.0]))
    assert (
        scale == pytest.approx(0.1)
        and zero == -128
        and q.tolist() == [-128, 127, -28]
        and q.dtype == np.int8
    )


def test_numbers_that_are_never_positive():
    q, scale, zero = quantize(np.array([-51.0, 0.0, -1.0]))
    assert (
        scale == pytest.approx(0.2) and zero == 127 and q.tolist() == [-128, 127, 122]
    )


def test_a_lopsided_range():
    scale, zero = compute_scale_zero_point(np.array([-1.0, 4.1]))
    assert scale == pytest.approx(0.02) and zero == -78
    assert isinstance(scale, float) and isinstance(zero, int)
    # -128 + 1 / 0.017137 is -69.65.
    assert compute_scale_zero_point(np.array([-1.0, 3.37]))[1] == -70


def test_zero_comes_back_as_exactly_zero():
    rng = np.random.default_rng(0)
    for low, high in ((-1, 3), (-7, 0.1), (-0.01, 5), (2, 3)):
        x = np.append(rng.uniform(low, high, size=50), 0.0)
        q, scale, zero = quantize(x)
        assert q[-1] == zero and back(q, scale, zero)[-1] == 0, (low, high)


def test_nobody_is_off_by_more_than_a_step():
    rng = np.random.default_rng(1)
    for low, high in ((-1, 3), (0, 6), (-9, -2), (99, 102)):
        x = rng.uniform(low, high, size=(20, 30))
        q, scale, zero = quantize(x)
        off = np.abs(back(q, scale, zero) - x)
        assert (
            q.shape == x.shape and off.max() <= scale and np.mean(off) < 0.3 * scale
        ), (low, high)


def test_the_range_includes_zero_even_if_the_numbers_do_not():
    assert compute_scale_zero_point(np.array([99.0, 102.0])) == (
        pytest.approx(0.4),
        -128,
    )
    assert compute_scale_zero_point(np.array([-102.0, -99.0])) == (
        pytest.approx(0.4),
        127,
    )


def test_the_largest_value_does_not_wrap_around():
    # Rounding the zero point shifts some of these ranges beyond the last step.
    for low in np.linspace(-1.01, -0.99, 21):
        q, _, _ = quantize(np.array([low, 1.0]))
        assert q[1] >= 126 and q[0] <= -127, low


def test_fewer_bits_have_fewer_steps():
    q, scale, zero = quantize(np.array([0.0, 1.0, 7.4, 15.0]), num_bits=4)
    assert (
        scale == pytest.approx(1)
        and zero == -8
        and q.tolist() == [-8, -7, -1, 7]
        and q.dtype == np.int8
    )


def test_nothing_but_zeros():
    q, scale, zero = quantize(np.zeros((2, 2)))
    assert scale == 1 and zero == -128 and (back(q, scale, zero) == 0).all()


def test_the_numbers_stay_as_they_were():
    x = np.array([1.0, -2.0])
    quantize(x)
    assert x.tolist() == [1, -2]

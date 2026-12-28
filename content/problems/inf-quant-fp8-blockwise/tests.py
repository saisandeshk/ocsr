import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
to_fp8 = _module.to_fp8
quantize_blocks = _module.quantize_blocks

# All numbers of the format that are not negative, from its definition.
NUMBERS = np.array(
    [f / 8 * 2.0**-6 for f in range(8)]
    + [
        (1 + f / 8) * 2.0**e
        for e in range(-6, 9)
        for f in range(8)
        if (1 + f / 8) * 2.0**e <= 448
    ]
)


def nearest(x):
    """The nearest number of the format, by trying them all."""
    return np.sign(x) * NUMBERS[np.abs(NUMBERS - np.abs(x)[..., None]).argmin(axis=-1)]


def test_a_few_numbers_by_hand():
    got = to_fp8(np.array([1.0, 1.05, 1.1, -2.3, 5.2, 300.0, 1.95]))
    assert np.allclose(got, [1, 1, 1.125, -2.25, 5, 288, 2])


def test_the_numbers_of_the_format_stay_as_they_are():
    assert len(NUMBERS) == 127
    assert np.array_equal(to_fp8(NUMBERS), NUMBERS) and np.array_equal(
        to_fp8(-NUMBERS), -NUMBERS
    )


def test_agrees_with_trying_all_numbers():
    rng = np.random.default_rng(0)
    x = rng.choice([-1, 1], size=(40, 50)) * 2.0 ** rng.uniform(-12, 8.8, size=(40, 50))
    assert np.allclose(to_fp8(x), nearest(x), rtol=1e-12, atol=0)


def test_below_the_smallest_exponent_the_steps_are_even():
    got = to_fp8(np.array([0.0, 0.0009, 0.0011, 0.0031, 0.0075, 0.0156]))
    assert np.allclose(got * 512, [0, 0, 1, 2, 4, 8])


def test_nothing_is_larger_than_448():
    assert np.array_equal(
        to_fp8(np.array([449.0, 479.0, -500.0, 1e9])), [448, 448, -448, 448]
    )


def test_every_block_has_its_own_scale():
    W = np.array(
        [
            [448.0, 1.0, 4.48, 0.0],
            [0.0, 0.0, 0.0, -1.05],
            [0.0, 0.0, 2.0, 2.0],
            [0.0, 0.0, 2.0, -896.0],
        ]
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        back, scales = quantize_blocks(W, 2)
    assert np.allclose(scales, [[1, 0.01], [1, 2]])
    want = W.copy()
    want[1, 3] = -1.04
    assert np.allclose(back, want)


def test_tables_that_are_not_square():
    W = np.random.default_rng(1).normal(size=(3, 9))
    back, scales = quantize_blocks(W, 3)
    assert back.shape == (3, 9) and scales.shape == (1, 3)
    for j in range(3):
        block = W[:, 3 * j : 3 * j + 3]
        s = np.abs(block).max() / 448
        assert np.isclose(scales[0, j], s) and np.allclose(
            back[:, 3 * j : 3 * j + 3], nearest(block / s) * s
        )


def test_the_relative_error_is_small_for_large_and_small_weights():
    W = 10.0 ** np.random.default_rng(2).uniform(-3, 0, size=(16, 16))
    W[::4, ::4] = 1
    back, _ = quantize_blocks(W, 4)
    assert np.max(np.abs(back - W) / W) < 1 / 16


def test_nothing_is_changed():
    W = np.array([[1.05, 2.0], [3.0, 4.0]])
    to_fp8(W)
    quantize_blocks(W, 1)
    assert W.tolist() == [[1.05, 2], [3, 4]]

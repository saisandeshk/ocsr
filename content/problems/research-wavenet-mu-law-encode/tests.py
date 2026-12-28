import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
mu_law_encode, mu_law_decode = _module.mu_law_encode, _module.mu_law_decode
to_codes, from_codes = _module.to_codes, _module.from_codes


def test_the_ends_and_the_middle_stay():
    x = np.array([-1.0, 0.0, 1.0])
    assert np.allclose(mu_law_encode(x), x) and np.allclose(mu_law_decode(x), x)


def test_values_with_whole_logarithms():
    # With mu = 15: 1 + 15 x is 2, 4 and 8 for these, and 1 + mu is 16 = 2^4.
    x = np.array([[1 / 15, 3 / 15], [7 / 15, -3 / 15]])
    y = np.array([[0.25, 0.5], [0.75, -0.5]])
    assert np.allclose(mu_law_encode(x, 15), y) and np.allclose(mu_law_decode(y, 15), x)


def test_a_quiet_value_is_stretched():
    assert np.isclose(
        mu_law_encode(np.array([0.01]))[0], math.log(3.55) / math.log(256)
    )
    assert np.isclose(
        mu_law_encode(np.array([-0.01]))[0], -math.log(3.55) / math.log(256)
    )


def test_there_and_back_also_for_tiny_values():
    x = np.concatenate([np.linspace(-1, 1, 101), 10.0 ** np.arange(-12, 0)])
    for mu in (1, 255, 65535):
        assert np.allclose(
            mu_law_decode(mu_law_encode(x, mu), mu), x, rtol=1e-9, atol=1e-24
        )


def test_the_codes_cover_exactly_256_numbers():
    codes = to_codes(np.linspace(-1, 1, 200_001))
    assert np.issubdtype(codes.dtype, np.integer)
    assert codes.min() == 0 and codes.max() == 255 and len(np.unique(codes)) == 256
    assert (np.diff(codes) >= 0).all() and to_codes(np.array([[0.0]])).tolist() == [
        [128]
    ]


def test_every_code_comes_back_to_itself():
    for mu in (3, 15, 255):
        codes = np.arange(mu + 1)
        assert np.array_equal(to_codes(from_codes(codes, mu), mu), codes)


def test_loud_and_less_loud_tones_keep_the_same_quality():
    wave = np.sin(np.arange(20_000) * 0.1)
    quality = []
    for loud in (0.9, 0.09, 0.01):
        x = loud * wave
        quality.append(
            10 * np.log10(np.mean(x**2) / np.mean((x - from_codes(to_codes(x))) ** 2))
        )
    assert min(quality) > 25 and quality[0] - quality[1] < 4


def test_what_is_passed_in_stays():
    x, codes = np.array([0.5, -0.5]), np.array([0, 200])
    to_codes(x)
    from_codes(codes)
    assert x.tolist() == [0.5, -0.5] and codes.tolist() == [0, 200]

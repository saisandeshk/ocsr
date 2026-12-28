import numpy as np

from _load import load_solution

mod = load_solution(__file__)
frequencies, wave_features = mod.frequencies, mod.wave_features


def off(features, target):
    return np.sqrt(
        np.mean(
            (features @ np.linalg.lstsq(features, target, rcond=None)[0] - target) ** 2
        )
    )


def test_frequencies_of_one_number():
    c = frequencies(3, 1)
    assert np.issubdtype(c.dtype, np.integer)
    np.testing.assert_array_equal(c, [[0], [1], [2], [3]])


def test_frequencies_of_two_numbers_are_sorted():
    np.testing.assert_array_equal(frequencies(1, 2), [[0, 0], [0, 1], [1, 0], [1, 1]])
    c = frequencies(2, 3)
    assert c.shape == (27, 3)
    np.testing.assert_array_equal(c @ [9, 3, 1], np.arange(27))


def test_waves_at_places_that_one_knows():
    # The range goes from 10 to 30, so these are 0, 1/4, 1/2 and 1.
    got = wave_features(
        np.array([[10.0], [15.0], [20.0], [30.0]]),
        np.array([10.0]),
        np.array([30.0]),
        2,
    )
    r = np.sqrt(0.5)
    np.testing.assert_allclose(
        got, [[1, 1, 1], [1, r, 0], [1, 0, -1], [1, -1, 1]], atol=1e-12
    )


def test_every_number_has_its_own_range():
    rng = np.random.default_rng(0)
    low, high = np.array([-2.0, 0.0, 100.0]), np.array([2.0, 0.5, 300.0])
    states = low + rng.random((5, 3)) * (high - low)
    got, c = wave_features(states, low, high, 2), frequencies(2, 3)
    assert got.shape == (5, 27)
    for i in range(5):
        for k in range(27):
            inside = sum(
                c[k, j] * (states[i, j] - low[j]) / (high[j] - low[j]) for j in range(3)
            )
            assert abs(got[i, k] - np.cos(np.pi * inside)) < 1e-9


def test_outside_of_the_range_the_waves_go_on():
    got = wave_features(np.array([[1.5], [-0.5]]), np.array([0.0]), np.array([1.0]), 2)
    np.testing.assert_allclose(got, [[1, 0, -1], [1, 0, -1]], atol=1e-12)


def test_an_arch_needs_the_second_wave():
    x = np.linspace(0, 1, 41)[:, None]
    arch = (4 * x * (1 - x))[:, 0]
    fits = [off(wave_features(x, np.zeros(1), np.ones(1), n), arch) for n in (1, 2, 8)]
    assert (
        abs(fits[0] - arch.std()) < 1e-9
        and fits[1] < 0.3 * fits[0]
        and fits[2] < 0.1 * fits[0]
    )


def test_only_mixed_waves_can_say_together():
    g = np.stack(np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 15)), -1).reshape(
        -1, 2
    )
    waves, c = wave_features(g, np.zeros(2), np.ones(2), 3), frequencies(3, 2)
    together = g[:, 0] * g[:, 1]
    assert off(waves, together) < 0.3 * off(waves[:, (c == 0).any(axis=1)], together)


def test_the_states_are_not_changed():
    states = np.array([[3.0, 4.0]])
    wave_features(states, np.zeros(2), np.full(2, 5.0), 2)
    np.testing.assert_array_equal(states, [[3, 4]])

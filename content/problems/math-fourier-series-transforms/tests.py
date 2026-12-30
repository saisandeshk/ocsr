import numpy as np

from _load import load_solution

_module = load_solution(__file__)
strength = _module.strength
notes = _module.notes


def wave(N, turns, height=1.0, start=0.0):
    return height * np.cos(2 * np.pi * turns * np.arange(N) / N + start)


def test_one_wave_of_four_numbers():
    # 3, 0, -3, 0 is a cosine of height 3 with one turn, and 0, 3, 0, -3 a sine.
    assert np.isclose(strength(np.array([3, 0, -3, 0]), 1), 3)
    got = strength(np.array([0, 3, 0, -3]), 1)
    assert np.isclose(got, 3) and isinstance(got, float)


def test_the_strength_does_not_depend_on_where_the_wave_begins():
    for start in np.linspace(0, 6, 13):
        assert np.isclose(strength(wave(50, 7, 2.5, start), 7), 2.5), start


def test_other_waves_cancel():
    signal = wave(64, 5, 1.0, 0.3) + wave(64, 9, 4.0, 1.0) + 10
    got = [strength(signal, k) for k in (4, 5, 6, 9, 20)]
    assert np.allclose(got, [0, 1, 0, 4, 0], atol=1e-9)


def test_agrees_with_the_fast_transform():
    for N in (16, 35):
        signal = np.random.default_rng(N).normal(size=N)
        want = np.abs(np.fft.rfft(signal)) * 2 / N
        for k in range(1, (N + 1) // 2):
            assert np.isclose(strength(signal, k), want[k]), (N, k)


def test_the_loudest_notes_from_low_to_high():
    signal = wave(400, 30, 1.0) + wave(400, 12, 3.0, 2.0) + wave(400, 50, 2.0, 1.0)
    # 400 numbers at 1000 per second last 0.4 seconds.
    assert np.allclose(notes(signal, 1000, 3), [30, 75, 125])
    assert np.allclose(notes(signal, 1000, 2), [30, 125]) and np.allclose(
        notes(signal, 1000, 1), [30]
    )


def test_a_frequency_need_not_be_a_whole_number():
    # Three turns in 16 numbers, of which 8 are measured per second.
    assert np.allclose(notes(wave(16, 3), 8, 1), [1.5])


def test_a_large_mean_is_no_note():
    signal = 100 + wave(90, 1, 0.1)
    got = notes(signal, 90, 1)
    assert np.allclose(got, [1]) and isinstance(got, list)


def test_the_highest_and_the_lowest_notes_are_found():
    for N, top in ((20, 9), (21, 10)):
        assert np.allclose(
            notes(wave(N, top, 1.0, 0.4) + wave(N, 1, 2.0), N, 2), [1, top]
        ), N


def test_the_signal_stays_as_it_was():
    signal = np.array([1, 2, 3, 4, 5])
    notes(signal, 5, 1)
    assert signal.tolist() == [1, 2, 3, 4, 5]

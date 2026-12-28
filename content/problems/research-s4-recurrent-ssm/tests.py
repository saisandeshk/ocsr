import numpy as np
from solution import hippo, recall, remember


def error(signal, N):
    return np.sqrt(np.mean((recall(remember(signal, N), len(signal)) - signal) ** 2))


def test_the_matrix_for_three_numbers():
    A, B = hippo(3)
    np.testing.assert_allclose(B, np.sqrt([1, 3, 5]))
    np.testing.assert_allclose(
        A, [[-1, 0, 0], [-np.sqrt(3), -2, 0], [-np.sqrt(5), -np.sqrt(15), -3]]
    )


def test_the_first_value_by_hand():
    # One number: x = 0 + (-x + 4), so x = 2. Then x = 2 + (-x + 10) / 2, so x = 14 / 3
    np.testing.assert_allclose(remember(np.array([4.0]), 1), [2])
    np.testing.assert_allclose(remember(np.array([4.0, 10.0]), 1), [14 / 3])


def test_every_step_solves_its_equation():
    signal, N = np.random.default_rng(0).normal(size=6), 4
    A, B = hippo(N)
    old, new = remember(signal[:-1], N), remember(signal, N)
    np.testing.assert_allclose(new, old + (A @ new + B * signal[-1]) / 6)


def test_the_state_draws_what_its_numbers_say():
    np.testing.assert_allclose(recall(np.array([2.0]), 3), [2, 2, 2])
    # The second polynomial is s itself, at -2/3, 0 and 2/3
    np.testing.assert_allclose(
        recall(np.array([0.0, 1.0]), 3),
        np.sqrt(3) * np.array([-2 / 3, 0, 2 / 3]),
        atol=1e-12,
    )


def test_a_smooth_curve_is_remembered_from_its_beginning():
    t = np.linspace(0, 1, 800)
    signal = np.cos(7 * t) - t**2
    assert error(signal, 10) < 0.02
    again = recall(remember(signal, 10), 800)
    assert abs(again[5] - signal[5]) < 0.15


def test_more_numbers_remember_more():
    signal = np.sin(np.linspace(0, 12, 1000))
    errors = [error(signal, N) for N in (2, 4, 8, 12)]
    assert errors == sorted(errors, reverse=True)
    assert errors[0] > 0.4 and errors[-1] < 0.02


def test_long_and_short_signals_have_the_same_description():
    short, long = (np.sin(np.linspace(0, 5, n)) for n in (500, 2000))
    np.testing.assert_allclose(remember(short, 6), remember(long, 6), atol=0.02)


def test_the_signal_is_not_changed():
    signal = np.arange(5.0)
    remember(signal, 3)
    np.testing.assert_array_equal(signal, np.arange(5.0))

import numpy as np

from _load import load_solution

LossScaler = load_solution(__file__).LossScaler

FINE = np.array([1.0, -2.0], dtype=np.float16)
TOO_LARGE = np.array([1.0, np.inf], dtype=np.float16)


def test_it_starts_with_the_usual_numbers():
    scaler = LossScaler()
    assert scaler.scale == 65536 and scaler.patience == 2000


def test_finite_gradients_are_divided_by_the_scale():
    got = LossScaler(scale=1024.0).unscale(
        np.array([[512.0, -1.0], [0.0, 2048.0]], dtype=np.float16)
    )
    assert np.allclose(got, [[0.5, -1 / 1024], [0, 2]]) and got.dtype == np.float32


def test_a_tiny_gradient_survives():
    true = 1e-8
    scaler = LossScaler(scale=65536.0)
    assert np.float16(true) == 0
    got = scaler.unscale(np.array([true * 65536], dtype=np.float16))
    assert np.allclose(got, [true], rtol=1e-3, atol=0)


def test_an_overflow_skips_the_step_and_halves_the_scale():
    for bad in (np.inf, -np.inf, np.nan):
        scaler = LossScaler(scale=64.0)
        assert scaler.unscale(np.array([1.0, bad], dtype=np.float16)) is None
        assert scaler.scale == 32


def test_the_scale_doubles_after_enough_good_steps():
    scaler, scales = LossScaler(scale=8.0, patience=3), []
    for _ in range(7):
        scaler.unscale(FINE)
        scales.append(scaler.scale)
    assert scales == [8, 8, 16, 16, 16, 32, 32]


def test_the_step_that_doubles_the_scale_uses_the_old_one():
    scaler = LossScaler(scale=4.0, patience=1)
    assert np.allclose(scaler.unscale(FINE), [0.25, -0.5]) and scaler.scale == 8
    assert np.allclose(scaler.unscale(FINE), [0.125, -0.25]) and scaler.scale == 16


def test_an_overflow_starts_the_count_anew():
    scaler, scales = LossScaler(scale=8.0, patience=2), []
    for grads in (FINE, TOO_LARGE, FINE, FINE, FINE, TOO_LARGE, TOO_LARGE):
        scaler.unscale(grads)
        scales.append(scaler.scale)
    assert scales == [8, 4, 4, 8, 8, 4, 2]


def test_the_gradients_passed_in_stay_as_they_were():
    grads = FINE.copy()
    LossScaler(scale=2.0).unscale(grads)
    assert np.array_equal(grads, FINE) and grads.dtype == np.float16

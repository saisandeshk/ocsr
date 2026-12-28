import numpy as np

from _load import load_solution

zoh_discretize = load_solution(__file__).zoh_discretize


def test_a_step_by_hand():
    # e ** -1 is left of the state, and the input comes in with (1 - 1/e) * 3 / 2.
    A_bar, B_bar = zoh_discretize(-2.0, 3.0, 0.5)
    assert np.isclose(A_bar, np.exp(-1))
    assert np.isclose(B_bar, (1 - np.exp(-1)) * 1.5)
    assert isinstance(A_bar, float) and isinstance(B_bar, float)


def test_after_a_long_time_only_the_input_counts():
    # The level at which nothing changes: A h + B x = 0, so h = -B x / A.
    A_bar, B_bar = zoh_discretize(-0.5, 4.0, 1000.0)
    assert np.isclose(A_bar, 0) and np.isclose(B_bar, 8)


def test_a_state_that_does_not_decay():
    with np.errstate(all="raise"):
        A_bar, B_bar = zoh_discretize(0.0, 2.0, 0.25)
        some, gains = zoh_discretize(np.array([0.0, -1.0]), 1.0, 1.0)
    assert A_bar == 1 and B_bar == 0.5
    assert np.allclose(some, [1, np.exp(-1)]) and np.allclose(
        gains, [1, 1 - np.exp(-1)]
    )


def test_no_time_changes_nothing():
    A_bar, B_bar = zoh_discretize(-1.5, 2.0, 0.0)
    assert A_bar == 1 and B_bar == 0


def test_tiny_steps_keep_their_digits():
    # For a small z, (e ** z - 1) / z is 1 + z / 2 + ...
    _, B_bar = zoh_discretize(-1.0, 1.0, np.array([1e-12, 1e-9, 1e-6]))
    want = np.array([1e-12, 1e-9, 1e-6]) * (1 - np.array([1e-12, 1e-9, 1e-6]) / 2)
    assert np.allclose(B_bar, want, rtol=1e-11, atol=0)


def test_every_state_and_every_word_has_its_own_step():
    rng = np.random.default_rng(0)
    A, B, delta = (
        -rng.uniform(0.1, 3, size=4),
        rng.normal(size=4),
        rng.uniform(0.01, 2, size=(6, 1)),
    )
    A_bar, B_bar = zoh_discretize(A, B, delta)
    assert A_bar.shape == B_bar.shape == (6, 4)
    assert np.allclose(A_bar, np.exp(delta * A))
    assert np.allclose(B_bar, (np.exp(delta * A) - 1) / A * B)


def test_two_half_steps_are_one_whole():
    a1, b1 = zoh_discretize(-0.7, 1.3, 0.4)
    a, b = zoh_discretize(-0.7, 1.3, 0.8)
    assert np.isclose(a1 * a1, a)
    assert np.isclose(a1 * b1 + b1, b)


def test_it_is_what_the_flow_does():
    # The flow in 200000 tiny steps of dh = (A h + B x) dt, from h = 2 with the input 3.
    A, B, delta, h, n = -1.2, 0.8, 1.5, 2.0, 200_000
    A_bar, B_bar = zoh_discretize(A, B, delta)
    dt = delta / n
    # n steps of h -> (1 + A dt) h + B x dt, as a geometric series
    shrink = (1 + A * dt) ** n
    want = shrink * h + B * 3 * dt * (1 - shrink) / (-A * dt)
    assert np.isclose(A_bar * h + B_bar * 3, want, rtol=1e-4)

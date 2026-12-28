import warnings

import numpy as np

from _load import load_solution

adagrad_step = load_solution(__file__).adagrad_step


def test_a_step_by_hand():
    # The sums become 16 + 9 and 0 + 4.
    w, s = adagrad_step(
        np.array([1.0, 1.0]), np.array([3.0, -2.0]), np.array([16.0, 0.0]), lr=0.5
    )
    assert np.allclose(s, [25, 4]) and np.allclose(w, [1 - 0.5 * 3 / 5, 1.5])


def test_the_first_step_has_the_same_length_for_all_gradients():
    g = np.array([1000.0, -0.001, 1.0])
    w, _ = adagrad_step(np.zeros(3), g, np.zeros(3), lr=0.1)
    assert np.allclose(w, [-0.1, 0.1, -0.1], rtol=1e-4)


def test_the_steps_shrink_with_the_root_of_their_number():
    w, s, before = np.zeros(1), np.zeros(1), []
    for _ in range(9):
        before.append(w[0])
        w, s = adagrad_step(w, np.array([-5.0]), s, lr=1.0)
    assert np.allclose(np.diff([*before, w[0]]), 1 / np.sqrt(np.arange(1, 10)))


def test_a_weight_without_gradients_stays_where_it_is():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        w, s = adagrad_step(
            np.array([2.0, 3.0]), np.array([0.0, 1.0]), np.zeros(2), lr=0.1
        )
    assert np.allclose(w, [2, 2.9]) and np.array_equal(s, [0, 1])


def test_epsilon_is_added_to_the_root():
    w, _ = adagrad_step(np.zeros(1), np.array([1.0]), np.zeros(1), lr=1.0, eps=1.0)
    assert np.allclose(w, [-0.5])
    w, _ = adagrad_step(np.zeros(1), np.array([1.0]), np.array([8.0]), lr=1.0, eps=1.0)
    assert np.allclose(w, [-0.25])


def test_other_units_give_the_same_steps():
    rng = np.random.default_rng(0)
    units, a, b = (
        np.array([1000.0, 0.01, 1.0]),
        (np.zeros(3), np.zeros(3)),
        (np.zeros(3), np.zeros(3)),
    )
    for g in rng.normal(size=(20, 3)):
        a, b = (
            adagrad_step(a[0], g, a[1], 0.1),
            adagrad_step(b[0], g * units, b[1], 0.1),
        )
    assert np.allclose(a[0], b[0], rtol=1e-4)


def test_tables_and_unchanged_inputs():
    w, g, s = np.ones((2, 3)), np.full((2, 3), 2.0), np.full((2, 3), 5.0)
    new_w, new_s = adagrad_step(w, g, s, 0.3)
    assert np.allclose(new_w, 0.8) and np.allclose(new_s, 9) and new_w.shape == (2, 3)
    assert (w == 1).all() and (g == 2).all() and (s == 5).all()

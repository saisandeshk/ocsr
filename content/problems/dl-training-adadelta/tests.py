import math

import numpy as np

from _load import load_solution

adadelta_step = load_solution(__file__).adadelta_step


def test_one_step_by_hand():
    # s = 0.5 * 2 + 0.5 * 16 = 9. Step: root of (3 + 1) / (9 + 1), times 4.
    # d = 0.5 * 3 + 0.5 * 6.4 = 4.7.
    w, s, d = adadelta_step(
        np.array([1.0]),
        np.array([4.0]),
        np.array([2.0]),
        np.array([3.0]),
        1.0,
        0.5,
        1.0,
    )
    assert (
        np.allclose(s, 9)
        and np.allclose(w, 1 - 4 * math.sqrt(0.4))
        and np.allclose(d, 4.7)
    )


def test_the_first_step_is_set_by_epsilon_alone():
    for eps in (1e-8, 1e-6, 1e-4):
        g = np.array([1.0, -50.0, 3000.0])
        w, _, _ = adadelta_step(
            np.zeros(3), g, np.zeros(3), np.zeros(3), 1.0, 0.95, eps
        )
        assert np.allclose(w, -math.sqrt(eps / 0.05) * np.sign(g), rtol=0.01)


def test_the_rate_does_not_enter_the_mean_of_the_steps():
    args = (
        np.array([1.0, 2.0]),
        np.array([3.0, -1.0]),
        np.array([0.5, 0.1]),
        np.array([0.2, 0.3]),
    )
    w, s, d = adadelta_step(*args, 1.0, 0.9, 1e-6)
    slow, s2, d2 = adadelta_step(*args, 0.1, 0.9, 1e-6)
    assert (
        np.allclose(args[0] - slow, 0.1 * (args[0] - w))
        and np.allclose(s, s2)
        and np.allclose(d, d2)
    )


def test_twenty_steps_agree_with_sums_over_the_past():
    rng = np.random.default_rng(0)
    w, s, d = rng.normal(size=(2, 3)), np.zeros((2, 3)), np.zeros((2, 3))
    want, grads, steps = w, [], []
    for _ in range(20):
        g = rng.normal(size=(2, 3))
        w, s, d = adadelta_step(w, g, s, d, 0.7, 0.8, 1e-3)
        mean = lambda past: sum(
            0.2 * 0.8 ** (len(past) - 1 - i) * x**2 for i, x in enumerate(past)
        )
        grads.append(g)
        steps.append(np.sqrt(mean(steps) + 1e-3) / np.sqrt(mean(grads) + 1e-3) * g)
        want = want - 0.7 * steps[-1]
        assert (
            np.allclose(w, want)
            and np.allclose(s, mean(grads))
            and np.allclose(d, mean(steps))
        )


def test_the_size_of_the_loss_makes_no_difference():
    ends = []
    for scale in (1.0, 1e4):
        w, s, d = np.zeros(1), np.zeros(1), np.zeros(1)
        for _ in range(300):
            w, s, d = adadelta_step(w, scale * 2 * (w - 3), s, d, 1.0, 0.95, 1e-6)
        ends.append(w[0])
    assert np.isclose(*ends, rtol=1e-3) and 0.5 < ends[0] < 3


def test_without_a_gradient_nothing_moves_and_the_means_fade():
    w, s, d = adadelta_step(
        np.array([1.0, 2.0]),
        np.zeros(2),
        np.array([4.0, 0.0]),
        np.array([1.0, 0.0]),
        1.0,
        0.9,
        1e-6,
    )
    assert (
        np.array_equal(w, [1, 2])
        and np.allclose(s, [3.6, 0])
        and np.allclose(d, [0.9, 0])
    )


def test_what_is_passed_in_stays():
    arrays = [np.full((2, 2), float(i)) for i in range(1, 5)]
    adadelta_step(*arrays, 1.0, 0.9, 1e-6)
    assert all((a == i).all() for i, a in enumerate(arrays, 1))

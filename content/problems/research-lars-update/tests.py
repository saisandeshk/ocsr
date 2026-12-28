import numpy as np

from _load import load_solution

lars_update = load_solution(__file__).lars_update


def test_one_step_by_hand():
    # Lengths 5 and 10, no decay: trust 0.1 * 5 / 10 = 0.05, times the rate 2 makes 0.1.
    w, v = lars_update(
        np.array([3.0, 4.0]), np.array([6.0, 8.0]), np.zeros(2), 2.0, eta=0.1, decay=0.0
    )
    assert np.allclose(v, [0.6, 0.8]) and np.allclose(w, [2.4, 3.2])


def test_the_decay_enters_direction_and_denominator():
    # Trust 1 * 5 / (10 + 2 * 5) = 0.25, direction (6, -8) + 2 * (3, 4) = (12, 0).
    w, v = lars_update(
        np.array([3.0, 4.0]),
        np.array([6.0, -8.0]),
        np.zeros(2),
        1.0,
        eta=1.0,
        decay=2.0,
    )
    assert np.allclose(v, [3, 0]) and np.allclose(w, [0, 4])


def test_the_velocity_keeps_the_rate_that_it_was_made_with():
    w, g = np.array([3.0, 4.0]), np.array([6.0, 8.0])
    _, v = lars_update(w, g, np.array([1.0, -2.0]), 0.0, momentum=0.5)
    assert np.allclose(v, [0.5, -1])
    new, v = lars_update(
        w, g, np.array([1.0, -2.0]), 2.0, eta=0.1, decay=0.0, momentum=0.5
    )
    assert np.allclose(v, [1.1, -0.2]) and np.allclose(new, w - v)


def test_the_length_of_the_step_does_not_depend_on_the_gradient():
    rng = np.random.default_rng(0)
    w, g = rng.normal(size=(5, 3)), rng.normal(size=(5, 3))
    for size in (1e-6, 1.0, 1e6):
        new, _ = lars_update(w, size * g, np.zeros((5, 3)), 7.0, eta=0.01, decay=0.0)
        assert np.isclose(np.linalg.norm(new - w), 0.07 * np.linalg.norm(w))


def test_a_matrix_has_one_length_and_not_one_for_each_row():
    w, g = np.array([[3.0, 0.0], [0.0, 4.0]]), np.array([[0.0, 1.0], [0.0, 0.0]])
    new, _ = lars_update(w, g, np.zeros((2, 2)), 1.0, eta=0.1, decay=0.0)
    assert np.allclose(new, [[3, -0.5], [0, 4]])


def test_a_layer_of_zeros_can_still_start():
    new, v = lars_update(np.zeros(3), np.array([1.0, 0.0, -2.0]), np.zeros(3), 0.1)
    assert np.allclose(new, [-0.1, 0, 0.2]) and np.allclose(v, -new)


def test_without_a_gradient_only_decay_and_velocity_are_left():
    new, v = lars_update(
        np.array([2.0, -4.0]), np.zeros(2), np.array([1.0, 1.0]), 0.1, decay=0.5
    )
    assert np.allclose(v, [1.0, 0.7]) and np.allclose(new, [1.0, -4.7])


def test_layers_of_any_size_learn_with_one_rate():
    # The same problem in two units: weights of 0.01 and of 100 come equally close.
    left = []
    for unit in (0.01, 100.0):
        goal, w, v = unit * np.array([1.0, -2.0, 3.0]), unit * np.ones(3), np.zeros(3)
        for t in range(200):
            w, v = lars_update(w, 1e3 * (w - goal), v, 10 * (1 - t / 200), decay=0.0)
        left.append(np.linalg.norm(w - goal) / unit)
    assert np.isclose(*left, rtol=1e-6) and left[0] < 0.05


def test_what_is_passed_in_stays():
    w, g, v = np.ones((2, 3)), np.full((2, 3), 2.0), np.full((2, 3), 3.0)
    lars_update(w, g, v, 0.5)
    assert (w == 1).all() and (g == 2).all() and (v == 3).all()

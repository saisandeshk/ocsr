import math

import numpy as np

from _load import load_solution

lamb_step = load_solution(__file__).lamb_step


def some(shape, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=shape), rng.normal(size=shape)


def test_the_first_step_by_hand():
    # The direction is the sign of the gradient, (1, -1) of length root 2.
    # The weights have the length 5.
    w, m, v = lamb_step(
        np.array([3.0, 4.0]),
        np.array([0.5, -20.0]),
        np.zeros(2),
        np.zeros(2),
        1,
        0.1,
        eps=0.0,
        decay=0.0,
    )
    step = 0.1 * 5 / math.sqrt(2)
    assert np.allclose(w, [3 - step, 4 + step])
    assert np.allclose(m, [0.05, -2]) and np.allclose(v, [0.00025, 0.4])


def test_every_layer_changes_by_the_same_share():
    for size in (1e-3, 1.0, 1e3):
        w, g = some((6, 4))
        new, _, _ = lamb_step(size * w, g, np.zeros((6, 4)), np.zeros((6, 4)), 1, 0.02)
        assert np.isclose(
            np.linalg.norm(new - size * w), 0.02 * size * np.linalg.norm(w)
        )


def test_the_decay_turns_the_step_and_does_not_lengthen_it():
    # r = (1, 1) + 1 * (0, 3) = (1, 4), of the length root 17.
    # The weights have the length 3.
    w, _, _ = lamb_step(
        np.array([0.0, 3.0]),
        np.ones(2),
        np.zeros(2),
        np.zeros(2),
        1,
        1.0,
        eps=0.0,
        decay=1.0,
    )
    assert np.allclose(w, np.array([0, 3]) - 3 / math.sqrt(17) * np.array([1, 4]))


def test_the_state_goes_on_from_step_to_step():
    w, _ = some((3, 2), seed=1)
    rng, m, v = np.random.default_rng(2), np.zeros((3, 2)), np.zeros((3, 2))
    mine, first, second = w.copy(), [], []
    for t in range(1, 6):
        g = rng.normal(size=(3, 2))
        first.append(g)
        w, m, v = lamb_step(w, g, m, v, t, 0.05, beta1=0.8, beta2=0.95)
        # The corrected averages, as weighted means over all gradients so far.
        late = np.arange(t - 1, -1, -1)
        a, b = 0.8**late, 0.95**late
        mean = np.tensordot(a, first, 1) / a.sum()
        square = np.tensordot(b, np.square(first), 1) / b.sum()
        r = mean / (np.sqrt(square) + 1e-6) + 0.01 * mine
        mine = mine - 0.05 * math.sqrt((mine**2).sum() / (r**2).sum()) * r
        assert np.allclose(w, mine)


def test_a_layer_of_zeros_takes_the_step_of_adam():
    w, _, _ = lamb_step(
        np.zeros(3),
        np.array([5.0, -0.01, 0.0]),
        np.zeros(3),
        np.zeros(3),
        1,
        0.1,
        eps=0.0 + 1e-12,
    )
    assert np.allclose(w, [-0.1, 0.1, 0])


def test_nothing_to_do_changes_nothing():
    w, m, v = lamb_step(
        np.array([1.0, 2.0]), np.zeros(2), np.zeros(2), np.zeros(2), 1, 0.1, decay=0.0
    )
    assert np.array_equal(w, [1, 2]) and not m.any() and not v.any()


def test_the_size_of_the_gradient_plays_no_part():
    w, g = some((4, 5), seed=3)
    small, large = (
        lamb_step(w, c * g, np.zeros((4, 5)), np.zeros((4, 5)), 1, 0.1, eps=1e-12)[0]
        for c in (0.01, 100)
    )
    assert np.allclose(small, large)


def test_what_is_passed_in_stays():
    w, g = some((2, 3), seed=4)
    m, v = np.ones((2, 3)), np.full((2, 3), 2.0)
    before = [a.copy() for a in (w, g, m, v)]
    lamb_step(w, g, m, v, 3, 0.1)
    assert all(np.array_equal(old, new) for old, new in zip(before, (w, g, m, v)))

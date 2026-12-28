import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
forward, inverse, log_density, random_step = (
    mod.forward,
    mod.inverse,
    mod.log_density,
    mod.random_step,
)


def plain(D, **other):
    """A step that changes nothing, except for what is given."""
    zero = lambda a: (np.zeros_like(a), np.zeros_like(a))
    return {
        "scale": np.ones(D),
        "bias": np.zeros(D),
        "W": np.eye(D),
        "net": zero,
        **other,
    }


def test_the_shift_comes_before_the_stretch():
    step = plain(2, scale=np.array([2.0, -0.5]), bias=np.array([1.0, 3.0]))
    y, logdet = forward(np.array([[1.0, 1.0], [0.0, -3.0]]), step)
    assert np.allclose(y, [[4, -2], [2, 0]]) and np.allclose(logdet, [0, 0])


def test_the_matrix_mixes_the_values_of_a_point():
    W = np.array([[1.0, 2.0], [0.0, -3.0]])
    y, logdet = forward(np.array([[1.0, 1.0], [0.0, 1.0], [5.0, 0.0]]), plain(2, W=W))
    assert np.allclose(y, [[3, -3], [2, -3], [5, 0]]) and np.allclose(
        logdet, [math.log(3)] * 3
    )


def test_the_coupling_changes_the_second_half_only():
    net = lambda a: (np.log(a), 10 * a)
    y, logdet = forward(np.array([[2.0, 4.0, 3.0, 5.0]]), plain(4, net=net))
    assert np.allclose(y, [[2, 4, 3 * 2 + 20, 5 * 4 + 40]]) and np.allclose(
        logdet, [math.log(8)]
    )


def test_every_step_can_be_undone():
    rng = np.random.default_rng(0)
    for D in (2, 6):
        x, step = rng.normal(size=(5, D)), random_step(D, 3)
        y, _ = forward(x, step)
        assert not np.allclose(y, x) and np.allclose(inverse(y, step), x)
        assert np.allclose(forward(inverse(x, step), step)[0], x)


def test_the_stretching_is_the_determinant_of_all_derivatives():
    rng = np.random.default_rng(1)
    x, step, h = rng.normal(size=(3, 4)), random_step(4, 5), 1e-6
    _, logdet = forward(x, step)
    assert logdet.shape == (3,)
    for n in range(3):
        J = [
            (
                forward(x[n : n + 1] + h * e, step)[0]
                - forward(x[n : n + 1] - h * e, step)[0]
            )[0]
            / (2 * h)
            for e in np.eye(4)
        ]
        assert np.isclose(logdet[n], np.linalg.slogdet(np.array(J))[1], atol=1e-6)


def test_without_steps_it_is_plain_noise():
    got = log_density(np.array([[0.0, 0.0], [3.0, 4.0]]), [])
    assert np.allclose(got, [-math.log(2 * math.pi), -12.5 - math.log(2 * math.pi)])


def test_a_stretched_cloud_has_the_density_of_its_spread():
    # Data with the spreads 2 and 0.5 around (1, -1) become plain noise.
    step = plain(2, scale=np.array([0.5, 2.0]), bias=np.array([-1.0, 1.0]))
    x = np.array([[1.0, -1.0], [3.0, 0.0]])
    one = lambda d, s: -(d**2) / (2 * s * s) - math.log(s * math.sqrt(2 * math.pi))
    assert np.allclose(
        log_density(x, [step]), [one(0, 2) + one(0, 0.5), one(2, 2) + one(1, 0.5)]
    )


def test_the_steps_follow_each_other_and_their_logarithms_add_up():
    x, steps = (
        np.random.default_rng(2).normal(size=(6, 4)),
        [random_step(4, s) for s in (7, 8, 9)],
    )
    z, total = x, 0
    for step in steps:
        z, logdet = forward(z, step)
        total = total + logdet
    assert np.allclose(log_density(x, steps), total + log_density(z, []))


def test_the_points_and_the_steps_stay_as_they_were():
    x, step = np.random.default_rng(3).normal(size=(4, 2)), random_step(2, 1)
    before = x.copy(), {k: step[k].copy() for k in ("scale", "bias", "W")}
    inverse(forward(x, step)[0], step)
    log_density(x, [step, step])
    assert np.array_equal(x, before[0]) and all(
        np.array_equal(step[k], v) for k, v in before[1].items()
    )

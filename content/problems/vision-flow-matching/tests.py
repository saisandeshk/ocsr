import numpy as np

from _load import load_solution

mod = load_solution(__file__)
flow_loss, flow_sample = mod.flow_loss, mod.flow_sample


def test_the_network_sees_a_point_on_the_line():
    seen = []
    x0, x1 = np.array([[0.0, 0.0], [1.0, 1.0]]), np.array([[4.0, 8.0], [3.0, 1.0]])
    t = np.array([0.25, 0.5])

    def predict(x, t):
        seen.append((x, t))
        return np.zeros_like(x)

    # The velocities are (4, 8) and (2, 0).
    got = flow_loss(predict, x0, x1, t)
    assert np.isclose(got, (16 + 64 + 4 + 0) / 4) and type(got) is float
    assert (
        len(seen) == 1
        and np.allclose(seen[0][0], [[1, 2], [2, 1]])
        and np.allclose(seen[0][1], t)
    )


def test_each_row_has_its_own_time():
    # As many rows as columns: times that lie along the columns would fit too.
    rng = np.random.default_rng(0)
    x0, x1, t = (
        rng.normal(size=(3, 3)),
        rng.normal(size=(3, 3)),
        np.array([0.0, 0.3, 1.0]),
    )
    want = np.stack([x0[0], 0.7 * x0[1] + 0.3 * x1[1], x1[2]])
    seen = []
    flow_loss(lambda x, t: seen.append(x) or x, x0, x1, t)
    assert np.allclose(seen[0], want)


def test_who_knows_the_velocity_has_no_loss():
    rng = np.random.default_rng(1)
    x0, x1 = rng.normal(size=(6, 2)), rng.normal(size=(6, 2))
    assert flow_loss(lambda x, t: x1 - x0, x0, x1, rng.random(6)) == 0.0


def test_a_constant_velocity_needs_one_step():
    x, v = np.array([[1.0, 2.0], [0.0, -1.0]]), np.array([[3.0, 0.0], [1.0, 1.0]])
    for steps in (1, 2, 7):
        assert np.allclose(flow_sample(lambda x, t: v, x, steps), x + v)


def test_the_times_start_at_zero_and_stop_before_one():
    seen = []
    flow_sample(lambda x, t: seen.append(t) or 0 * x, np.zeros((3, 2)), 4)
    assert np.allclose(seen, [[0.0] * 3, [0.25] * 3, [0.5] * 3, [0.75] * 3])


def test_every_step_goes_on_from_the_last_place():
    # The velocity is the place itself: each step multiplies by 1 + 1 / steps.
    x = np.array([[1.0, -2.0]])
    assert np.allclose(flow_sample(lambda x, t: x, x, 10), x * 1.1**10)


def test_one_step_leads_to_the_mean_and_many_to_the_pictures():
    data = np.array([[3.0, 0.0], [0.0, 3.0], [-3.0, -1.0]])
    predict, noise = (
        mod.best_velocity(data),
        np.random.default_rng(2).normal(size=(200, 2)),
    )
    assert np.allclose(flow_sample(predict, noise, 1), data.mean(axis=0))
    distance = np.linalg.norm(flow_sample(predict, noise, 40)[:, None] - data, axis=2)
    assert (
        distance.min(axis=1).max() < 0.01
        and (np.bincount(distance.argmin(axis=1)) > 30).all()
    )


def test_the_best_velocity_has_the_lowest_loss():
    rng = np.random.default_rng(3)
    data = np.array([[2.0, 0.0], [-2.0, 1.0]])
    x0, x1, t = (
        rng.normal(size=(20_000, 2)),
        data[rng.integers(2, size=20_000)],
        rng.random(20_000),
    )
    best = mod.best_velocity(data)
    floor = flow_loss(best, x0, x1, t)
    assert 0.3 < floor < flow_loss(lambda x, t: 0.9 * best(x, t), x0, x1, t)


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(4)
    x0, x1, t = rng.normal(size=(4, 2)), rng.normal(size=(4, 2)), rng.random(4)
    before = [v.copy() for v in (x0, x1, t)]
    flow_loss(lambda x, t: x, x0, x1, t)
    flow_sample(lambda x, t: x, x0, 3)
    assert all(np.array_equal(a, b) for a, b in zip((x0, x1, t), before))

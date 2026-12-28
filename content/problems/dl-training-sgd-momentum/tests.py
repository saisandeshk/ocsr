import numpy as np

from _load import load_solution

step = load_solution(__file__).sgd_momentum_step


def test_from_a_standstill_it_is_a_plain_step():
    (param,), (velocity,) = step(
        [np.array([1.0, 2.0])], [np.array([3.0, -4.0])], [np.zeros(2)], lr=0.1
    )
    assert np.allclose(velocity, [3, -4])
    assert np.allclose(param, [0.7, 2.4])


def test_the_old_velocity_counts_with_its_share():
    (param,), (velocity,) = step(
        [np.array([1.0])], [np.array([2.0])], [np.array([10.0])], lr=0.1, momentum=0.5
    )
    assert np.allclose(velocity, [7])
    assert np.allclose(param, [0.3])


def test_the_step_uses_the_new_velocity():
    # Without a gradient it rolls on, and slows down.
    (param,), (velocity,) = step(
        [np.array([0.0])], [np.array([0.0])], [np.array([10.0])], lr=1.0, momentum=0.9
    )
    assert np.allclose(velocity, [9])
    assert np.allclose(param, [-9])


def test_without_momentum_only_the_present_gradient_counts():
    (param,), (velocity,) = step(
        [np.array([1.0])], [np.array([2.0])], [np.array([99.0])], lr=0.1, momentum=0.0
    )
    assert np.allclose(velocity, [2])
    assert np.allclose(param, [0.8])


def test_every_array_has_a_velocity_of_its_own():
    params, grads = [np.zeros((2, 2)), np.zeros(3)], [np.ones((2, 2)), np.full(3, -1.0)]
    new, velocities = step(
        params, grads, [np.full((2, 2), 2.0), np.zeros(3)], lr=1.0, momentum=0.5
    )
    assert np.allclose(new[0], np.full((2, 2), -2))
    assert np.allclose(new[1], np.ones(3))
    assert [v.shape for v in velocities] == [(2, 2), (3,)]


def test_three_steps_as_pytorch_takes_them():
    # torch.optim.SGD([w], lr=0.1, momentum=0.9) from (1, 2), with these gradients.
    params, velocities = [np.array([1.0, 2.0])], [np.zeros(2)]
    want = [[0.9, 2.2], [0.76, 2.37], [0.664, 2.123]]
    for grad, after in zip([[1.0, -2.0], [0.5, 0.1], [-0.3, 4.0]], want):
        params, velocities = step(params, [np.array(grad)], velocities, lr=0.1)
        assert np.allclose(params[0], after)


def test_what_was_passed_in_stays():
    param, grad, velocity = np.array([1.0]), np.array([2.0]), np.array([3.0])
    step([param], [grad], [velocity], lr=0.1)
    assert (param[0], grad[0], velocity[0]) == (1.0, 2.0, 3.0)


def test_it_gets_through_a_narrow_valley_sooner():
    # f = (x^2 + 50 y^2) / 2. The steep direction allows no rate above 0.04
    # for plain steps.
    curvature = np.array([1.0, 50.0])

    def steps_needed(lr, momentum):
        point, velocity = [np.array([10.0, 1.0])], [np.zeros(2)]
        for n in range(1, 1000):
            point, velocity = step(
                point, [curvature * point[0]], velocity, lr, momentum
            )
            if np.abs(point[0]).max() < 1e-3:
                return n
        return 1000

    assert steps_needed(0.039, 0.0) > 200
    assert steps_needed(0.032, 0.75) < 50

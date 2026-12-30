import numpy as np

from _load import load_solution

adam_step = load_solution(__file__).adam_step


def test_the_first_step_is_as_long_as_the_learning_rate():
    (param,), _, _ = adam_step(
        [np.zeros(3)],
        [np.array([500.0, 1e-4, -3.0])],
        [np.zeros(3)],
        [np.zeros(3)],
        1,
        lr=0.1,
    )
    assert np.allclose(param, [-0.1, -0.1, 0.1], atol=1e-4)


def test_the_averages_come_back_uncorrected():
    _, (m,), (v,) = adam_step(
        [np.zeros(1)], [np.array([10.0])], [np.zeros(1)], [np.zeros(1)], 1
    )
    assert np.allclose(m, [1.0])
    assert np.allclose(v, [0.1])


def test_three_steps_as_pytorch_takes_them():
    # torch.optim.Adam([w], lr=0.1) from (1, 2), with these gradients.
    params, m, v = [np.array([1.0, 2.0])], [np.zeros(2)], [np.zeros(2)]
    want = [
        [0.900000001, 2.0999999995],
        [0.8067820382981611, 2.1632042436361556],
        [0.7537598390422293, 2.127923765820515],
    ]
    for t, (grad, after) in enumerate(
        zip([[1.0, -2.0], [0.5, 0.1], [-0.3, 4.0]], want), start=1
    ):
        params, m, v = adam_step(params, [np.array(grad)], m, v, t, lr=0.1)
        assert np.allclose(params[0], after, atol=1e-12)


def test_each_average_uses_a_beta_of_its_own():
    # With beta1 = 0 the direction is the present gradient,
    # and with beta2 = 0.5 the size is the root of (4 + 2 * 36) / 3 ...
    params, m, v = [np.zeros(1)], [np.zeros(1)], [np.zeros(1)]
    for t, grad in enumerate((2.0, 6.0), start=1):
        before = params[0]
        params, m, v = adam_step(
            params, [np.array([grad])], m, v, t, lr=1.0, beta1=0.0, beta2=0.5
        )
    # ... because the averages of 4 and 36 have the shares 1/4 and 1/2, divided by 3/4.
    assert np.allclose(before - params[0], 6 / np.sqrt((4 + 2 * 36) / 3))


def test_epsilon_is_added_to_the_size():
    # In the first step, the direction and the size are both 2: 2 / (2 + 3).
    zeros = [np.zeros(1)], [np.zeros(1)]
    (param,), _, _ = adam_step([np.ones(1)], [np.full(1, 2.0)], *zeros, 1, lr=1, eps=3)
    assert np.allclose(param, 1 - 2 / 5)


def test_a_weight_without_a_gradient_stays():
    with np.errstate(all="raise"):
        (param,), _, _ = adam_step(
            [np.array([5.0])], [np.zeros(1)], [np.zeros(1)], [np.zeros(1)], 1
        )
    assert np.array_equal(param, [5.0])


def test_gradients_that_disagree_make_short_steps():
    def way(grads):
        params, m, v = [np.zeros(1)], [np.zeros(1)], [np.zeros(1)]
        for t, g in enumerate(grads, start=1):
            before = params[0]
            params, m, v = adam_step(params, [np.array([g])], m, v, t, lr=1.0)
        return abs((params[0] - before)[0])

    assert way([1.0] * 50) > 0.99
    assert way([1.0, -1.0] * 25) < 0.1


def test_every_array_has_a_state_of_its_own():
    params, grads = [np.zeros((2, 2)), np.zeros(3)], [np.ones((2, 2)), np.full(3, -1.0)]
    zeros = lambda: [np.zeros((2, 2)), np.zeros(3)]
    new, m, v = adam_step(params, grads, zeros(), zeros(), 1, lr=0.5)
    assert np.allclose(new[0], np.full((2, 2), -0.5))
    assert np.allclose(new[1], np.full(3, 0.5))
    assert [a.shape for a in m] == [a.shape for a in v] == [(2, 2), (3,)]


def test_what_was_passed_in_stays():
    param, grad, m, v = (np.array([x]) for x in (1.0, 2.0, 3.0, 4.0))
    adam_step([param], [grad], [m], [v], 5)
    assert (param[0], grad[0], m[0], v[0]) == (1.0, 2.0, 3.0, 4.0)

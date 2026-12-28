import numpy as np

from _load import load_solution

adamw_step = load_solution(__file__).adamw_step
adam_step = load_solution("dl-training-adam-full-update").adam_step


def test_a_weight_without_a_gradient_shrinks():
    (param,), _, _ = adamw_step(
        [np.array([10.0, -4.0])],
        [np.zeros(2)],
        [np.zeros(2)],
        [np.zeros(2)],
        1,
        lr=0.1,
        weight_decay=0.5,
    )
    assert np.allclose(param, [9.5, -3.8])


def test_without_decay_it_is_adam():
    rng = np.random.default_rng(0)
    state = [[rng.normal(size=4)] for _ in range(3)] + [[rng.uniform(size=4)]]
    for got, want in zip(adamw_step(*state, 7, weight_decay=0.0), adam_step(*state, 7)):
        assert np.allclose(got[0], want[0])


def test_the_pull_does_not_depend_on_the_gradient():
    params, grads = [np.full(4, 10.0)], [np.array([1e-3, 1.0, 1e3, -1e3])]
    zeros = lambda: [np.zeros(4)]
    adam, _, _ = adam_step(params, grads, zeros(), zeros(), 1, lr=0.1)
    adamw, _, _ = adamw_step(
        params, grads, zeros(), zeros(), 1, lr=0.1, weight_decay=0.2
    )
    assert np.allclose(adam[0] - adamw[0], 0.1 * 0.2 * 10)


def test_the_averages_know_nothing_of_the_decay():
    params, grads = [np.array([100.0])], [np.array([1.0])]
    _, (m,), (v,) = adamw_step(
        params, grads, [np.zeros(1)], [np.zeros(1)], 1, weight_decay=0.9
    )
    assert np.allclose(m, [0.1])
    assert np.allclose(v, [0.001])


def test_three_steps_as_pytorch_takes_them():
    # torch.optim.AdamW([w], lr=0.1, weight_decay=0.1) from (1, 2),
    # with these gradients.
    params, m, v = [np.array([1.0, 2.0])], [np.zeros(2)], [np.zeros(2)]
    want = [
        [0.890000001, 2.0799999995],
        [0.7878820382881611, 2.1224042436411557],
        [0.7269810186493477, 2.0658997233891037],
    ]
    for t, (grad, after) in enumerate(
        zip([[1.0, -2.0], [0.5, 0.1], [-0.3, 4.0]], want), start=1
    ):
        params, m, v = adamw_step(
            params, [np.array(grad)], m, v, t, lr=0.1, weight_decay=0.1
        )
        assert np.allclose(params[0], after, atol=1e-12)


def test_every_array_is_pulled():
    params, zeros = (
        [np.full((2, 2), 4.0), np.full(3, -4.0)],
        lambda: [np.zeros((2, 2)), np.zeros(3)],
    )
    new, _, _ = adamw_step(
        params, zeros(), zeros(), zeros(), 1, lr=0.5, weight_decay=0.5
    )
    assert np.allclose(new[0], np.full((2, 2), 3.0))
    assert np.allclose(new[1], np.full(3, -3.0))


def test_what_was_passed_in_stays():
    param, grad, m, v = (np.array([x]) for x in (1.0, 2.0, 3.0, 4.0))
    adamw_step([param], [grad], [m], [v], 5)
    assert (param[0], grad[0], m[0], v[0]) == (1.0, 2.0, 3.0, 4.0)

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
weight_norm, weight_norm_grads = _module.weight_norm, _module.weight_norm_grads


def some(out=3, inp=5, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(out, inp)) * rng.uniform(0.1, 9, size=(out, 1)), rng.normal(
        size=out
    ) * 4


def test_one_row_by_hand():
    assert np.allclose(weight_norm(np.array([[3.0, 4.0]]), np.array([10.0])), [[6, 8]])


def test_every_row_has_its_own_length():
    v, g = some()
    w = weight_norm(v, g)
    assert w.shape == (3, 5) and np.allclose(np.linalg.norm(w, axis=1), np.abs(g))
    for i in range(3):
        assert np.allclose(w[i], g[i] * v[i] / np.sqrt((v[i] ** 2).sum()))


def test_the_length_of_v_has_no_effect():
    v, g = some(2, 4, seed=1)
    assert np.allclose(
        weight_norm(v * np.array([[100.0], [0.01]]), g), weight_norm(v, g)
    )


def test_the_gradients_of_one_row_by_hand():
    # u = (0.6, 0.8). Along u: 0.6.
    # The rest is (1, 0) - 0.6 u = (0.64, -0.48), times 10 / 5.
    grad_v, grad_g = weight_norm_grads(
        np.array([[3.0, 4.0]]), np.array([10.0]), np.array([[1.0, 0.0]])
    )
    assert np.allclose(grad_g, [0.6]) and np.allclose(grad_v, [[1.28, -0.96]])


def test_the_gradients_agree_with_small_differences():
    v, g = some(seed=2)
    target = np.random.default_rng(3).normal(size=v.shape)
    loss = lambda v, g: ((weight_norm(v, g) - target) ** 2 * np.arange(1, 6)).sum()
    grad_v, grad_g = weight_norm_grads(
        v, g, 2 * (weight_norm(v, g) - target) * np.arange(1, 6)
    )
    assert grad_v.shape == (3, 5) and grad_g.shape == (3,)
    for index in np.ndindex(v.shape):
        step = np.zeros(v.shape)
        step[index] = 1e-6
        assert np.isclose(
            grad_v[index], (loss(v + step, g) - loss(v - step, g)) / 2e-6, atol=1e-5
        )
    for i in range(3):
        step = np.eye(3)[i] * 1e-6
        assert np.isclose(
            grad_g[i], (loss(v, g + step) - loss(v, g - step)) / 2e-6, atol=1e-5
        )


def test_the_gradient_of_v_is_perpendicular_to_v():
    v, g = some(4, 6, seed=4)
    grad_v, _ = weight_norm_grads(v, g, np.random.default_rng(5).normal(size=v.shape))
    assert np.allclose((grad_v * v).sum(axis=1), 0) and np.linalg.norm(grad_v) > 0.1


def test_an_arrow_ten_times_as_long_turns_a_hundredth_as_much():
    v, g = some(1, 4, seed=6)
    grad_w = np.random.default_rng(7).normal(size=(1, 4))
    turns = []
    for scale in (1, 10):
        grad_v, _ = weight_norm_grads(v * scale, g, grad_w)
        turns.append(
            np.linalg.norm(
                weight_norm(v * scale - 1e-5 * grad_v, g) - weight_norm(v, g)
            )
        )
    assert np.isclose(turns[0] / turns[1], 100, rtol=0.01)


def test_what_is_passed_in_stays():
    v, g = some(seed=8)
    grad_w = np.ones(v.shape)
    before = v.copy(), g.copy()
    weight_norm(v, g)
    weight_norm_grads(v, g, grad_w)
    assert (
        np.array_equal(v, before[0])
        and np.array_equal(g, before[1])
        and np.array_equal(grad_w, np.ones(v.shape))
    )

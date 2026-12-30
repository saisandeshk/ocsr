import numpy as np

from _load import load_solution

mod = load_solution(__file__)
total_variation, tv_gradient, denoise = (
    mod.total_variation,
    mod.tv_gradient,
    mod.denoise,
)


def test_all_neighbors_below_and_beside_count():
    x = np.array([[1.0, 4.0], [3.0, 2.0]])
    assert total_variation(x) == (2 + 2) + (3 + 1) and isinstance(
        total_variation(x), float
    )


def test_an_even_picture_has_none():
    assert total_variation(np.full((4, 5), 7.0)) == 0 and np.all(
        tv_gradient(np.full((4, 5), 7.0)) == 0
    )


def test_a_step_and_a_ramp_cost_the_same():
    step, ramp = np.zeros((1, 9)), np.linspace(0, 1, 9)[None]
    step[0, 4:] = 1
    assert np.isclose(total_variation(step), 1) and np.isclose(total_variation(ramp), 1)
    assert np.isclose(total_variation(ramp.T), 1)


def test_the_gradient_agrees_with_small_steps():
    x = np.random.default_rng(0).normal(size=(4, 5))
    for eps in (0.01, 0.5):
        soft = lambda x: sum(
            np.sqrt(np.diff(x, axis=a) ** 2 + eps**2).sum() for a in (0, 1)
        )
        grad = tv_gradient(x, eps)
        for i in np.ndindex(x.shape):
            h = np.zeros_like(x)
            h[i] = 1e-6
            assert np.isclose(grad[i], (soft(x + h) - soft(x - h)) / 2e-6, atol=1e-5)


def test_one_step_of_the_descent():
    noisy = np.array([[0.0, 1.0, 5.0]])
    got = denoise(noisy, 2.0, 1, 0.1)
    assert np.allclose(got, noisy - 0.1 * 2 * tv_gradient(noisy)) and np.array_equal(
        denoise(noisy, 2.0, 0, 0.1), noisy
    )


def test_the_picture_is_pulled_back_to_the_noisy_one():
    noisy = np.random.default_rng(1).normal(size=(5, 5))
    x = denoise(noisy, 0.05, 2000, 0.02)
    assert np.allclose(x - noisy + 0.05 * tv_gradient(x), 0, atol=1e-6)


def test_noise_goes_and_the_edge_stays():
    clean = np.zeros((10, 10))
    clean[:, 5:] = 4
    noisy = clean + 0.4 * np.random.default_rng(2).normal(size=(10, 10))
    x = denoise(noisy, 0.4, 600, 0.01)
    assert np.abs(x - clean).mean() < 0.6 * np.abs(noisy - clean).mean()
    assert np.all(x[:, 5] - x[:, 4] > 3) and np.isclose(x.mean(), noisy.mean())


def test_the_noisy_picture_stays_as_it_was():
    noisy = np.arange(6.0).reshape(2, 3)
    denoise(noisy, 1.0, 3, 0.1)
    assert np.array_equal(noisy, np.arange(6.0).reshape(2, 3))

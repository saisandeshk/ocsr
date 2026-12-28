import numpy as np

from _load import load_solution

mod = load_solution(__file__)
gram_matrix, content_loss, style_loss = (
    mod.gram_matrix,
    mod.content_loss,
    mod.style_loss,
)


def small_steps(f, x):
    grad = np.zeros_like(x)
    for i in np.ndindex(x.shape):
        step = np.zeros_like(x)
        step[i] = 1e-5
        grad[i] = (f(x + step) - f(x - step)) / 2e-5
    return grad


def test_the_gram_matrix_by_hand():
    F = np.array([[[1.0, 2.0]], [[3.0, 0.0]]])
    assert np.allclose(gram_matrix(F), np.array([[5, 3], [3, 9]]) / 4)


def test_the_gram_matrix_agrees_with_all_pairs_of_maps():
    F = np.random.default_rng(0).normal(size=(4, 3, 5))
    want = [[(F[a] * F[b]).sum() / 60 for b in range(4)] for a in range(4)]
    assert np.allclose(gram_matrix(F), want)


def test_shuffled_places_have_the_same_style():
    rng = np.random.default_rng(1)
    F = rng.normal(size=(3, 4, 6))
    mixed = F.reshape(3, 24)[:, rng.permutation(24)].reshape(3, 6, 4)
    assert np.isclose(style_loss(mixed, F)[0], 0) and content_loss(F, F)[0] == 0
    assert content_loss(mixed.reshape(3, 4, 6), F)[0] > 0.5


def test_the_content_loss_and_its_gradient():
    rng = np.random.default_rng(2)
    F, goal = rng.normal(size=(2, 2, 3, 4))
    loss, grad = content_loss(F, goal)
    assert isinstance(loss, float) and np.isclose(loss, ((F - goal) ** 2).sum() / 24)
    assert np.allclose(grad, small_steps(lambda F: content_loss(F, goal)[0], F))


def test_the_style_loss_is_the_mean_over_all_pairs():
    F, goal = np.array([[[2.0]], [[0.0]]]), np.array([[[0.0]], [[2.0]]])
    # The matrices are [[2, 0], [0, 0]] and [[0, 0], [0, 2]].
    assert np.isclose(style_loss(F, goal)[0], (4 + 4) / 4)


def test_the_gradient_of_the_style_loss():
    rng = np.random.default_rng(3)
    F, goal = rng.normal(size=(3, 2, 4)), rng.normal(size=(3, 5, 3))
    loss, grad = style_loss(F, goal)
    assert isinstance(loss, float) and grad.shape == F.shape
    assert np.allclose(grad, small_steps(lambda F: style_loss(F, goal)[0], F))


def test_a_sum_of_both_can_be_made_smaller():
    rng = np.random.default_rng(4)
    F, photo, painting = rng.normal(size=(3, 2, 6, 6))
    total = lambda F: content_loss(F, photo)[0] + 5 * style_loss(F, painting)[0]
    before = total(F)
    for _ in range(100):
        F = F - 3 * (content_loss(F, photo)[1] + 5 * style_loss(F, painting)[1])
    assert total(F) < before / 10


def test_the_maps_stay_as_they_were():
    F, goal = np.ones((2, 2, 2)), np.zeros((2, 2, 2))
    style_loss(F, goal), content_loss(F, goal)
    assert np.all(F == 1) and np.all(goal == 0)

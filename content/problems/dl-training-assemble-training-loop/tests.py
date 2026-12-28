import numpy as np

from _load import load_solution

_module = load_solution(__file__)
mse_loss_and_grad, train_one_epoch = _module.mse_loss_and_grad, _module.train_one_epoch


def test_the_loss_and_its_gradient_by_hand():
    loss, grad = mse_loss_and_grad(np.array([[3.0], [5.0]]), np.array([[1.0], [1.0]]))
    assert loss == 10  # (4 + 16) / 2
    assert isinstance(loss, float)
    assert np.allclose(grad, [[2], [4]])  # 2 * 2 / 2 and 2 * 4 / 2


def test_the_mean_runs_over_all_elements():
    loss, grad = mse_loss_and_grad(
        np.array([[1.0, 2.0, 3.0], [0.0, 0.0, 0.0]]), np.zeros((2, 3))
    )
    assert np.isclose(loss, 14 / 6)
    assert np.allclose(grad, np.array([[2, 4, 6], [0, 0, 0]]) / 6)


def test_the_gradient_is_the_measured_slope():
    rng = np.random.default_rng(0)
    pred, target = rng.normal(size=(3, 2)), rng.normal(size=(3, 2))
    _, grad = mse_loss_and_grad(pred, target)
    h = 1e-6
    for i in np.ndindex(3, 2):
        step = np.zeros((3, 2))
        step[i] = h
        up, down = (mse_loss_and_grad(p, target)[0] for p in (pred + step, pred - step))
        assert np.isclose(grad[i], (up - down) / (2 * h))


def test_one_batch_is_one_step():
    # At 0 the prediction is 0, the errors are -2 and -4, and their gradients -2 and -4.
    # The weight gets -2 * 1 - 4 * 3 = -14, and the bias -6.
    batch = (np.array([[1.0], [3.0]]), np.array([[2.0], [4.0]]))
    weight, bias, loss = train_one_epoch([batch], np.zeros((1, 1)), np.zeros(1), lr=0.1)
    assert np.allclose(weight, [[1.4]])
    assert np.allclose(bias, [0.6])
    assert loss == 10


def test_the_second_batch_uses_the_new_weights():
    a = (np.array([[1.0]]), np.array([[1.0]]))
    weight, bias, first = train_one_epoch([a], np.zeros((1, 1)), np.zeros(1), lr=0.1)
    want = train_one_epoch([a], weight, bias, lr=0.1)
    got = train_one_epoch([a, a], np.zeros((1, 1)), np.zeros(1), lr=0.1)
    assert np.allclose(got[0], want[0])
    assert np.allclose(got[1], want[1])
    assert np.isclose(got[2], (first + want[2]) / 2)


def test_every_example_counts_the_same_in_the_loss():
    # With lr = 0 nothing moves.
    # Three examples have the loss 1, and one has 25: the mean is 7, not 13.
    big = (np.zeros((3, 1)), np.ones((3, 1)))
    small = (np.zeros((1, 1)), np.full((1, 1), 5.0))
    _, _, loss = train_one_epoch([big, small], np.zeros((1, 1)), np.zeros(1), lr=0.0)
    assert np.isclose(loss, 7)
    assert isinstance(loss, float)


def test_it_finds_the_weights_behind_the_data():
    rng = np.random.default_rng(1)
    true_weight, true_bias = (
        np.array([[2.0, -1.0, 0.5], [0.0, 3.0, 1.0]]),
        np.array([1.0, -2.0]),
    )
    x = rng.normal(size=(50, 3))
    y = x @ true_weight.T + true_bias
    batches = [(x[i : i + 8], y[i : i + 8]) for i in range(0, 50, 8)]
    weight, bias = np.zeros((2, 3)), np.zeros(2)
    for _ in range(100):
        weight, bias, loss = train_one_epoch(batches, weight, bias, lr=0.2)
    assert loss < 1e-8
    assert np.allclose(weight, true_weight, atol=1e-3)
    assert np.allclose(bias, true_bias, atol=1e-3)


def test_a_loader_that_can_be_walked_through_only_once():
    batches = ((np.ones((n, 1)), np.ones((n, 1))) for n in (2, 1))
    _, _, loss = train_one_epoch(batches, np.zeros((1, 1)), np.zeros(1), lr=0.0)
    assert np.isclose(loss, 1)


def test_the_old_weights_stay_as_they_were():
    weight, bias = np.ones((1, 1)), np.ones(1)
    batch = (np.array([[1.0]]), np.array([[9.0]]))
    train_one_epoch([batch, batch], weight, bias, lr=0.1)
    assert np.array_equal(weight, [[1]])
    assert np.array_equal(bias, [1])

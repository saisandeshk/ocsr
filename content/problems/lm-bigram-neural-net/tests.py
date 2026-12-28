import numpy as np

from _load import load_solution

_module = load_solution(__file__)
loss, gradient, train = (
    _module.bigram_net_loss,
    _module.bigram_net_gradient,
    _module.train_bigram_net,
)


def softmax(W):
    return np.exp(W) / np.exp(W).sum(axis=1, keepdims=True)


def test_a_network_that_knows_nothing():
    xs, ys = np.array([0, 1, 2]), np.array([1, 1, 0])
    assert np.isclose(loss(np.zeros((5, 5)), xs, ys), np.log(5))


def test_the_loss_by_hand():
    # The rows have the probabilities (1/4, 3/4) and (1/2, 1/2).
    W = np.log(np.array([[1.0, 3.0], [2.0, 2.0]]))
    assert np.isclose(
        loss(W, np.array([0, 1]), np.array([1, 0])),
        -(np.log(3 / 4) + np.log(1 / 2)) / 2,
    )


def test_large_scores_do_not_overflow():
    W = np.array([[1000.0, 0.0], [0.0, 1000.0]])
    with np.errstate(all="raise", under="ignore"):
        assert np.isclose(loss(W, np.array([0]), np.array([1])), 1000)
        assert np.allclose(gradient(W, np.array([0]), np.array([1])), [[1, -1], [0, 0]])


def test_one_pair_moves_one_row():
    got = gradient(np.zeros((3, 3)), np.array([1]), np.array([2]))
    assert np.allclose(got, [[0, 0, 0], [1 / 3, 1 / 3, -2 / 3], [0, 0, 0]])


def test_a_symbol_that_comes_often_gets_all_of_its_shares():
    # Three times 0 -> 1 is the same as once, for a mean.
    got = gradient(np.zeros((2, 2)), np.array([0, 0, 0]), np.array([1, 1, 1]))
    assert np.allclose(got, [[0.5, -0.5], [0, 0]])


def test_the_gradient_is_the_measured_slope():
    rng = np.random.default_rng(0)
    W, xs, ys, h = (
        rng.normal(size=(4, 4)),
        rng.integers(0, 4, size=30),
        rng.integers(0, 4, size=30),
        1e-5,
    )
    got = gradient(W, xs, ys)
    assert got.shape == (4, 4)
    for i in np.ndindex(4, 4):
        step = np.zeros((4, 4))
        step[i] = h
        assert np.isclose(
            got[i], (loss(W + step, xs, ys) - loss(W - step, xs, ys)) / (2 * h)
        )


def test_no_steps_leave_it_at_zero_and_one_step_is_the_gradient():
    xs, ys = np.array([0, 1]), np.array([1, 1])
    assert np.array_equal(train(xs, ys, 3, 0, 1.0), np.zeros((3, 3)))
    assert np.allclose(
        train(xs, ys, 3, 1, 0.5), -0.5 * gradient(np.zeros((3, 3)), xs, ys)
    )


def test_it_learns_what_one_could_have_counted():
    # After 0: once 0, twice 1, once 2. After 1: 1 and 2. After 2 nothing was seen.
    xs, ys = np.array([0, 0, 0, 0, 1, 1]), np.array([0, 1, 1, 2, 1, 2])
    probs = softmax(train(xs, ys, 3, 4000, 2.0))
    assert np.allclose(probs[0], [0.25, 0.5, 0.25], atol=1e-3)
    assert np.allclose(probs[1], [0, 0.5, 0.5], atol=2e-3)
    assert np.allclose(probs[2], 1 / 3)


def test_what_was_passed_in_stays():
    W, xs, ys = np.ones((2, 2)), np.array([0, 1]), np.array([1, 0])
    gradient(W, xs, ys)
    loss(W, xs, ys)
    assert np.array_equal(W, np.ones((2, 2)))
    assert np.array_equal(xs, [0, 1])

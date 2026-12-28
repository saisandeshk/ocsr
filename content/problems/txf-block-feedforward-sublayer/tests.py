import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
feedforward_sublayer, feedforward_backward = (
    _module.feedforward_sublayer,
    _module.feedforward_backward,
)


def _case(*batch, d=3, h=5, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=shape) for shape in ((*batch, d), (h, d), (h,), (d, h), (d,))
    ]


def test_one_word_by_hand():
    # The hidden layer is GELU of 1 and of -1: 1 * 0.8413 and -1 * 0.1587.
    # Their sum is 0.6827.
    x, W1, W2 = np.array([[1.0]]), np.array([[1.0], [-1.0]]), np.array([[1.0, 1.0]])
    got = feedforward_sublayer(x, W1, np.zeros(2), W2, np.array([10.0]))
    assert np.allclose(got, [[10 + math.erf(1 / math.sqrt(2))]])


def test_the_length_of_the_vectors_stays():
    assert feedforward_sublayer(*_case(2, 4)).shape == (2, 4, 3)


def test_every_word_is_computed_alone():
    x, *weights = _case(2, 4, seed=1)
    want = feedforward_sublayer(x, *weights)
    for b in range(2):
        for t in range(4):
            assert np.allclose(feedforward_sublayer(x[b, t], *weights), want[b, t])


def test_the_activation_stands_between_the_layers():
    x, W1, b1, W2, b2 = _case(4, seed=2)
    up = feedforward_sublayer(x, W1, 0 * b1, W2, 0 * b2)
    down = feedforward_sublayer(-x, W1, 0 * b1, W2, 0 * b2)
    # GELU(a) - GELU(-a) is a, so the difference is what the two matrices do without it.
    assert np.allclose(up - down, x @ W1.T @ W2.T)
    assert not np.allclose(up, x @ W1.T @ W2.T / 2)


def test_the_gradients_have_the_shapes_of_what_they_belong_to():
    case = _case(2, 4)
    grads = feedforward_backward(np.ones((2, 4, 3)), *case)
    assert [g.shape for g in grads] == [a.shape for a in case]


def test_the_gradients_agree_with_small_steps():
    case = _case(2, 2, seed=3)
    grad_output, h = np.random.default_rng(4).normal(size=(2, 2, 3)), 1e-6
    loss = lambda: (grad_output * feedforward_sublayer(*case)).sum()
    for a, grad in zip(case, feedforward_backward(grad_output, *case)):
        for at in np.ndindex(a.shape):
            old = a[at]
            a[at] = old + h
            above = loss()
            a[at] = old - h
            below = loss()
            a[at] = old
            assert np.isclose(grad[at], (above - below) / (2 * h), atol=1e-7)


def test_a_word_without_a_gradient_gets_none():
    case = _case(4, seed=5)
    grad_output = np.ones((4, 3))
    grad_output[2] = 0
    grad_x = feedforward_backward(grad_output, *case)[0]
    assert np.all(grad_x[2] == 0)
    assert np.all(grad_x[[0, 1, 3]] != 0)


def test_the_arrays_stay_as_they_were():
    arrays = [np.ones((4, 3)), *_case(4, seed=6)]
    before = [a.copy() for a in arrays]
    feedforward_backward(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))

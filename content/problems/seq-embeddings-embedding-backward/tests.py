import numpy as np

from _load import load_solution

embedding_backward = load_solution(__file__).embedding_backward


def test_each_gradient_goes_to_its_row():
    got = embedding_backward(np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([3, 1]), 5)
    assert got.tolist() == [[0, 0], [3, 4], [0, 0], [1, 2], [0, 0]]


def test_a_token_that_comes_up_again_gets_the_sum():
    got = embedding_backward(
        np.array([[1.0], [10.0], [100.0], [1000.0]]), np.array([2, 0, 2, 2]), 3
    )
    assert got.tolist() == [[10], [0], [1101]]


def test_a_batch_of_sentences():
    ids = np.array([[0, 1, 1], [2, 1, 0]])
    grad = np.arange(12.0).reshape(2, 3, 2)
    assert embedding_backward(grad, ids, 4).tolist() == [
        [10, 12],
        [14, 17],
        [6, 7],
        [0, 0],
    ]


def test_the_shape_is_that_of_the_table():
    assert embedding_backward(
        np.ones((2, 3, 5)), np.zeros((2, 3), dtype=int), 7
    ).shape == (7, 5)


def test_it_agrees_with_one_hot_rows():
    rng = np.random.default_rng(0)
    ids, grad = rng.integers(0, 6, size=40), rng.normal(size=(40, 3))
    assert np.allclose(embedding_backward(grad, ids, 6), np.eye(6)[ids].T @ grad)


def test_it_agrees_with_two_small_steps():
    rng = np.random.default_rng(1)
    table, ids, w = (
        rng.normal(size=(4, 2)),
        np.array([[1, 1], [3, 1]]),
        rng.normal(size=(2, 2, 2)),
    )

    def loss(t):
        return np.sum(np.tanh(t[ids]) * w)

    grad = (1 - np.tanh(table[ids]) ** 2) * w
    got = embedding_backward(grad, ids, 4)
    for i in np.ndindex(table.shape):
        step = np.zeros_like(table)
        step[i] = 1e-6
        assert np.isclose(
            got[i], (loss(table + step) - loss(table - step)) / 2e-6, atol=1e-8
        )


def test_nothing_that_was_passed_in_is_changed():
    grad, ids = np.ones((3, 2)), np.array([0, 0, 1])
    embedding_backward(grad, ids, 2)[:] = 9
    assert (grad == 1).all() and ids.tolist() == [0, 0, 1]

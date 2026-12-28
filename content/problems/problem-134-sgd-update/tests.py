import numpy as np

from _load import load_solution

update = load_solution(__file__).update


def test_two_different_rows():
    W = np.array([[1.0, 1.0], [2.0, 2.0], [3.0, 3.0]])
    assert update(W, np.array([2, 0]), np.array([[1.0, 0.0], [0.0, 10.0]]), 0.5) is None
    assert np.allclose(W, [[1, -4], [2, 2], [2.5, 3]])


def test_a_row_that_occurs_three_times():
    W = np.zeros((2, 2))
    update(W, np.array([1, 1, 1]), np.array([[1.0, 0.0], [2.0, 0.0], [4.0, 1.0]]), 1.0)
    assert np.allclose(W, [[0, 0], [-7, -1]])


def test_agrees_with_one_word_at_a_time():
    rng = np.random.default_rng(0)
    for shape in ((30,), (4, 5), (2, 3, 4), (3, 3)):
        W, ids, grads = (
            rng.normal(size=(6, 3)),
            rng.integers(0, 6, size=shape),
            rng.normal(size=(*shape, 3)),
        )
        want = W.copy()
        for place in np.ndindex(shape):
            want[ids[place]] -= 0.3 * grads[place]
        update(W, ids, grads, 0.3)
        assert np.allclose(W, want), shape


def test_agrees_with_the_matrix_form():
    rng = np.random.default_rng(1)
    W, ids, G = (
        rng.normal(size=(4, 2)),
        np.array([3, 0, 3, 3, 1]),
        rng.normal(size=(5, 2)),
    )
    want = W - 0.1 * np.eye(4)[ids].T @ G
    update(W, ids, G, 0.1)
    assert np.allclose(W, want)


def test_an_empty_batch_changes_nothing():
    W = np.ones((3, 2))
    update(W, np.zeros(0, dtype=int), np.zeros((0, 2)), 0.1)
    assert np.array_equal(W, np.ones((3, 2)))


def test_a_large_table_and_many_steps():
    rng = np.random.default_rng(2)
    W = np.zeros((200_000, 16))
    grads = np.ones((50, 16))
    ids = rng.integers(0, 200_000, size=(2000, 50))
    for row in ids:
        update(W, row, grads, 1.0)
    assert np.array_equal(-W[:, 0], np.bincount(ids.ravel(), minlength=200_000))


def test_only_the_table_is_changed():
    W, ids, grads = np.zeros((2, 1)), np.array([1, 1]), np.array([[1.0], [2.0]])
    update(W, ids, grads, 0.1)
    assert (
        ids.tolist() == [1, 1]
        and grads.tolist() == [[1], [2]]
        and np.allclose(W, [[0], [-0.3]])
    )

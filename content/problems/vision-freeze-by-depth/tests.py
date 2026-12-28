import numpy as np

from _load import load_solution

mod = load_solution(__file__)
train_head = mod.train_head


class Body:
    """A frozen layer that counts what goes through it."""

    def __init__(self, D, F, seed=0):
        self.W, self.calls = np.random.default_rng(seed).normal(size=(D, F)), []

    def __call__(self, X):
        self.calls.append(len(X))
        return np.maximum(X @ self.W, 0)


def some(N=90, D=6, classes=4, seed=0):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, classes, N)
    return rng.normal(size=(N, D)) + 2 * np.eye(D)[y], y


def test_each_picture_goes_through_the_body_once():
    X, y = some()
    body = Body(6, 16)
    train_head(body, X, y, 4, epochs=30, lr=0.1, batch=25)
    assert body.calls == [25, 25, 25, 15]


def test_new_pictures_go_through_in_pieces_too():
    X, y = some()
    body = Body(6, 16)
    predict = train_head(body, X, y, 4, epochs=2, lr=0.1, batch=40)
    body.calls.clear()
    got = predict(X[:81])
    assert (
        body.calls == [40, 40, 1]
        and got.shape == (81,)
        and np.issubdtype(got.dtype, np.integer)
    )


def test_the_head_is_that_of_plain_gradient_descent():
    X, y = some(N=50, classes=3)
    body = Body(6, 5)
    predict = train_head(body, X, y, 3, epochs=7, lr=0.3)
    H, W = body(X), np.zeros((5, 3))
    for _ in range(7):
        grad = np.zeros_like(W)
        for h, t in zip(H, y):
            p = np.exp(h @ W - (h @ W).max())
            p /= p.sum()
            p[t] -= 1
            grad += np.outer(h, p)
        W -= 0.3 * grad / 50
    new = np.random.default_rng(9).normal(size=(200, 6)) * 3
    assert np.array_equal(predict(new), np.argmax(body(new) @ W, axis=1))


def test_the_size_of_the_pieces_changes_nothing():
    X, y = some()
    new, _ = some(seed=5)
    a, b = (train_head(Body(6, 12), X, y, 4, 40, 0.2, batch=b)(new) for b in (7, 1000))
    assert np.array_equal(a, b)


def test_without_training_the_lowest_class_wins():
    X, y = some()
    assert set(train_head(Body(6, 8), X, y, 4, epochs=0, lr=1.0)(X).tolist()) == {0}


def test_the_head_learns_something():
    X, y = some(N=300)
    new, y_new = some(N=300, seed=1)
    predict = train_head(Body(6, 64), X, y, 4, epochs=300, lr=0.1)
    assert (predict(new) == y_new).mean() > 0.75


def test_nothing_that_was_passed_in_is_changed():
    X, y = some()
    a, b = X.copy(), y.copy()
    train_head(Body(6, 8), X, y, 4, epochs=3, lr=0.1)
    assert np.array_equal(X, a) and np.array_equal(y, b)

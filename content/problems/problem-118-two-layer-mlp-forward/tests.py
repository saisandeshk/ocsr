import numpy as np

from _load import load_solution

_module = load_solution(__file__)
forward = _module.forward
through_points = _module.through_points


def test_a_small_network_by_hand():
    X = np.array([[1.0, 2.0]])
    W1, b1 = np.array([[1.0, 1.0], [2.0, -3.0], [0.0, 1.0]]), np.array([0.0, 1.0, -1.0])
    # Before the cut: 3, -3 and 1.
    hidden, y = forward(X, W1, b1, np.array([[2.0, 5.0, 1.0]]), np.array([10.0]))
    assert np.allclose(hidden, [[3, 0, 1]]) and np.allclose(y, [[17]])


def test_agrees_with_one_example_at_a_time():
    rng = np.random.default_rng(0)
    for N, D, H, K in ((6, 3, 5, 2), (4, 4, 4, 4)):
        X, W1, b1 = rng.normal(size=(N, D)), rng.normal(size=(H, D)), rng.normal(size=H)
        W2, b2 = rng.normal(size=(K, H)), rng.normal(size=K)
        hidden, y = forward(X, W1, b1, W2, b2)
        assert hidden.shape == (N, H) and y.shape == (N, K)
        for n in range(N):
            h = np.array(
                [
                    max(0, sum(W1[i, j] * X[n, j] for j in range(D)) + b1[i])
                    for i in range(H)
                ]
            )
            assert np.allclose(hidden[n], h) and np.allclose(y[n], W2 @ h + b2)


def values(xs, ys, x):
    W1, b1, W2, b2 = through_points(xs, ys)
    assert W1.shape == (len(xs) - 1, 1) and b1.shape == (len(xs) - 1,)
    assert W2.shape == (1, len(xs) - 1) and b2.shape == (1,)
    h = np.maximum(0, np.asarray(x, float)[:, None] @ W1.T + b1)
    return (h @ W2.T + b2)[:, 0]


def test_a_single_line():
    got = values(np.array([1.0, 3.0]), np.array([5.0, 9.0]), [1, 2, 3])
    assert np.allclose(got, [5, 7, 9])


def test_through_every_point_and_straight_in_between():
    rng = np.random.default_rng(1)
    xs, ys = np.sort(rng.uniform(-3, 3, size=9)), rng.normal(size=9)
    x = np.linspace(xs[0], xs[-1], 200)
    assert np.allclose(values(xs, ys, xs), ys) and np.allclose(
        values(xs, ys, x), np.interp(x, xs, ys)
    )


def test_the_first_value_to_the_left_of_all_points():
    got = values(np.array([-1.0, 0.0, 2.0]), np.array([3.0, 7.0, 1.0]), [-100, -2, -1])
    assert np.allclose(got, [3, 3, 3])


def test_more_points_come_closer_to_a_curve():
    x, off = np.linspace(0, 6, 500), []
    for P in (7, 13, 25):
        xs = np.linspace(0, 6, P)
        off.append(np.abs(values(xs, np.sin(xs), x) - np.sin(x)).max())
    assert off[0] / off[1] > 3 and off[1] / off[2] > 3.5


def test_whole_numbers_and_unchanged_inputs():
    xs, ys = np.array([0, 2, 3]), np.array([1, 0, 5])
    assert np.allclose(values(xs, ys, [0, 1, 2, 3]), [1, 0.5, 0, 5])
    assert xs.tolist() == [0, 2, 3] and ys.tolist() == [1, 0, 5]

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
street, widest_street = mod.street, mod.widest_street


def groups(seed, gap=2.0, n=12):
    """Two heaps that a slanted street keeps apart."""
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.repeat([-1, 1], n))
    angle = rng.uniform(0, 2 * np.pi)
    u, v = (
        np.array([np.cos(angle), np.sin(angle)]),
        np.array([-np.sin(angle), np.cos(angle)]),
    )
    along, across = (
        rng.normal(size=2 * n) * 2,
        y * (gap / 2 + rng.exponential(size=2 * n)),
    )
    return along[:, None] * v + across[:, None] * u + rng.normal(size=2) * 3, y


def test_a_street_along_an_axis():
    X = np.array([[0.0, 5.0], [2.0, -1.0], [6.0, 0.0], [9.0, 2.0]])
    got = street(X, np.array([-1, -1, 1, 1]), np.array([1.0, 0.0]))
    assert got == pytest.approx((4.0, -4.0)) and [type(v) for v in got] == [
        float,
        float,
    ]


def test_the_length_of_the_direction_does_not_matter():
    X, y = groups(0)
    w = np.array([0.3, -0.7])
    assert street(X, y, w) == pytest.approx(street(X, y, 100 * w))


def test_the_other_way_around_there_is_no_street():
    X = np.array([[0.0, 0.0], [1.0, 0.0], [3.0, 0.0]])
    assert street(X, np.array([-1, -1, 1]), np.array([-1.0, 0.0]))[0] == pytest.approx(
        -3.0
    )


def test_two_points_are_met_in_the_middle():
    u, b, width = widest_street(np.array([[1.0, 1.0], [4.0, 5.0]]), np.array([-1, 1]))
    assert (
        width == pytest.approx(5.0)
        and np.allclose(u, [0.6, 0.8])
        and b == pytest.approx(-(0.6 * 2.5 + 0.8 * 3))
    )


def test_two_posts_on_one_side():
    # The class 1 stands on the line y = 3, and the single point below lies between
    # its two points.
    X = np.array([[-5.0, 3.0], [5.0, 3.0], [1.0, 1.0]])
    u, b, width = widest_street(X, np.array([1, 1, -1]))
    assert (
        np.allclose(u, [0, 1])
        and b == pytest.approx(-2.0)
        and width == pytest.approx(2.0)
    )


def test_no_direction_is_better():
    for seed in range(6):
        X, y = groups(seed)
        width = widest_street(X, y)[2]
        angles = np.linspace(0, 2 * np.pi, 5000, endpoint=False)
        s = X @ np.array([np.cos(angles), np.sin(angles)])
        most = (s[y == 1].min(axis=0) - s[y == -1].max(axis=0)).max()
        assert most - 1e-9 <= width <= most + 0.01 and width >= 2


def test_the_edges_are_equally_far_from_the_middle():
    X, y = groups(7)
    u, b, width = widest_street(X, y)
    room = y * (X @ u + b)
    assert np.isclose(np.linalg.norm(u), 1) and np.isclose(room.min(), width / 2)
    assert (
        np.isclose(room[y == 1].min(), room[y == -1].min())
        and 2 <= np.isclose(room, width / 2).sum() <= 3
    )


def test_only_the_posts_count():
    X, y = groups(8)
    u, b, width = widest_street(X, y)
    posts = y * (X @ u + b) < width / 2 + 1e-9
    assert posts.sum() < 4 and widest_street(X[posts], y[posts])[2] == pytest.approx(
        width
    )


def test_groups_that_overlap_have_a_negative_width():
    X = np.array([[0.0, 0.0], [2.0, 0.0], [1.0, 1.0], [1.0, -1.0], [1.0, 0.1]])
    assert widest_street(X, np.array([1, 1, -1, -1, 1]))[2] < 0


def test_it_agrees_with_scikit_learn():
    svm = pytest.importorskip("sklearn.svm")
    X, y = groups(9)
    model = svm.SVC(kernel="linear", C=1e6).fit(X, y)
    u, b, width = widest_street(X, y)
    length = np.linalg.norm(model.coef_)
    assert 2 / length == pytest.approx(width, rel=1e-2) and np.allclose(
        model.coef_[0] / length, u, atol=1e-2
    )

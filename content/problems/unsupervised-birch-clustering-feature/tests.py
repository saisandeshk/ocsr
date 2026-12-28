import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
summary, join, radius, birch = mod.summary, mod.join, mod.radius, mod.birch


def test_the_summary_of_two_points():
    n, s, q = summary(np.array([[1.0, 2.0], [3.0, 0.0]]))
    assert (
        n == 2
        and s.tolist() == [4, 2]
        and q == 14
        and isinstance(n, int)
        and isinstance(q, float)
    )


def test_the_radius_of_two_points_is_half_their_distance():
    got = radius(summary(np.array([[0.0, 0.0], [6.0, 8.0]])))
    assert got == pytest.approx(5) and type(got) is float
    assert radius(summary(np.array([[0.1, 0.2, 0.7]]))) == pytest.approx(0, abs=1e-7)


def test_the_radius_agrees_with_the_distances():
    X = np.random.default_rng(0).normal(3, 2, size=(40, 3))
    want = np.sqrt(np.mean([((x - X.mean(axis=0)) ** 2).sum() for x in X]))
    assert radius(summary(X)) == pytest.approx(want)


def test_joined_summaries_are_the_summary_of_all():
    X = np.random.default_rng(1).normal(size=(30, 2))
    a, b = summary(X[:7]), summary(X[7:])
    before = a[1].copy()
    got, want = join(a, b), summary(X)
    assert (
        got[0] == 30
        and np.allclose(got[1], want[1])
        and got[2] == pytest.approx(want[2])
    )
    assert np.array_equal(a[1], before) and a[0] == 7


def test_equal_points_never_give_nan():
    for value in (0.1, 1 / 3, 1e5 / 7):
        assert radius(summary(np.full((9, 4), value))) >= 0


def test_near_points_share_a_heap_and_far_ones_do_not():
    heaps = birch(np.array([[0.0], [10.0], [1.0], [11.0], [0.5]]), 1.0)
    assert [n for n, _, _ in heaps] == [3, 2] and [
        float(s[0]) for _, s, _ in heaps
    ] == [1.5, 21]


def test_the_threshold_holds_with_the_new_point():
    X = np.array([[0.0], [2.0], [4.0]])
    # 0 and 2 have the radius 1. With 4 it would be 1.63.
    assert [n for n, _, _ in birch(X, 1.0)] == [2, 1] and [
        n for n, _, _ in birch(X, 1.7)
    ] == [3]
    assert [n for n, _, _ in birch(X, 0.99)] == [1, 1, 1]


def test_every_heap_keeps_to_the_threshold_and_no_point_is_lost():
    X = np.random.default_rng(2).normal(size=(200, 2)) * 5
    copy = X.copy()
    heaps = birch(X, 1.2)
    assert 3 < len(heaps) < 200 and max(radius(h) for h in heaps) <= 1.2
    assert sum(h[0] for h in heaps) == 200 and np.allclose(
        sum(h[1] for h in heaps), X.sum(axis=0)
    )
    assert np.array_equal(X, copy)


def test_only_the_nearest_heap_is_asked():
    # The heap at 1 is wide. For 4 it is nearer than the heap at 8, but has no room.
    # The one at 8 is not asked.
    X = np.array([[0.0], [2.0], [8.0], [4.0]])
    assert [n for n, _, _ in birch(X, 1.5)] == [2, 1, 1]

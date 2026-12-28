import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
join_closest = _module.join_closest


def _by_definition(X, clusters, link):
    """Clusters as lists of rows, and every distance worked out
    from the points again."""
    groups, heights = [[i] for i in range(len(X))], []
    choose = min if link == "single" else max
    while len(groups) > clusters:
        best = None
        for a in range(len(groups)):
            for b in range(a + 1, len(groups)):
                h = choose(
                    np.sqrt(np.sum((X[i] - X[j]) ** 2))
                    for i in groups[a]
                    for j in groups[b]
                )
                if best is None or h < best[0]:
                    best = h, a, b
        h, a, b = best
        heights.append(h)
        groups[a] = sorted(groups[a] + groups.pop(b))
        groups.sort()
    labels = np.zeros(len(X), int)
    for n, group in enumerate(groups):
        labels[group] = n
    return labels.tolist(), heights


def test_three_points_by_hand():
    X = np.array([[0.0, 0], [3, 4], [0, 1]])
    labels, heights = join_closest(X, 1, "single")
    assert labels.tolist() == [0, 0, 0] and np.allclose(heights, [1, np.sqrt(18)])
    labels, heights = join_closest(X, 1, "complete")
    assert np.allclose(heights, [1, 5])


def test_the_clusters_are_numbered_as_they_appear():
    X = np.array([[9.0], [0.0], [9.5], [5.0], [0.2]])
    for link in ("single", "complete"):
        assert join_closest(X, 3, link)[0].tolist() == [0, 1, 0, 2, 1]


def test_a_chain_is_kept_or_cut():
    X = np.array([[0.0], [1.0], [2.1], [3.3], [4.6], [6.0], [10.0]])
    assert join_closest(X, 2, "single")[0].tolist() == [0, 0, 0, 0, 0, 0, 1]
    assert join_closest(X, 2, "complete")[0].tolist() == [0, 0, 0, 0, 1, 1, 1]


def test_random_points_against_the_definition():
    rng = np.random.default_rng(0)
    for link in ("single", "complete"):
        for clusters in (1, 2, 5, 11):
            X = rng.normal(size=(14, 2))
            labels, heights = join_closest(X, clusters, link)
            want_labels, want_heights = _by_definition(X, clusters, link)
            assert labels.tolist() == want_labels and np.allclose(heights, want_heights)


def test_equal_distances_start_at_the_smallest_rows():
    X = np.array([[0.0], [1.0], [2.0], [3.0]])
    assert join_closest(X, 3, "single")[0].tolist() == [0, 0, 1, 2]
    assert join_closest(X, 2, "complete")[0].tolist() == [0, 0, 1, 1]
    # On a grid nearly everything is tied.
    grid = np.random.default_rng(1).integers(0, 3, size=(12, 2)).astype(float)
    for link in ("single", "complete"):
        labels, heights = join_closest(grid, 3, link)
        want_labels, want_heights = _by_definition(grid, 3, link)
        assert labels.tolist() == want_labels and np.allclose(heights, want_heights)


def test_the_heights_never_fall():
    X = np.random.default_rng(2).normal(size=(40, 3))
    for link in ("single", "complete"):
        heights = join_closest(X, 1, link)[1]
        assert (
            len(heights) == 39
            and heights == sorted(heights)
            and all(type(h) is float for h in heights)
        )


def test_as_many_clusters_as_points():
    labels, heights = join_closest(np.array([[1.0], [1.0], [2.0]]), 3, "single")
    assert labels.tolist() == [0, 1, 2] and heights == []


def test_an_unknown_link_is_refused():
    with pytest.raises(ValueError):
        join_closest(np.zeros((3, 1)), 1, "mean")


def test_the_points_stay_as_they_were():
    X = np.random.default_rng(3).normal(size=(9, 2))
    before = X.copy()
    join_closest(X, 2, "complete")
    assert np.array_equal(X, before)

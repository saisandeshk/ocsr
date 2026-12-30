import numpy as np
import pytest

from _load import load_solution

seeded_kmeans = load_solution(__file__).seeded_kmeans


def test_two_heaps_and_two_seeds():
    X = np.array([[0.0], [1.0], [2.0], [10.0], [11.0], [12.0]])
    labels, centers = seeded_kmeans(X, np.array([-1, -1, 1, -1, 0, -1]))
    assert labels.tolist() == [1, 1, 1, 0, 0, 0] and centers.tolist() == [[11], [1]]


def test_a_kept_seed_stays_in_its_group():
    X = np.array([[0.0], [1.0], [2.0], [9.0], [10.0], [11.0]])
    seeds = np.array([0, -1, -1, 1, 0, -1])
    labels, centers = seeded_kmeans(X, seeds)
    assert labels.tolist() == [0, 0, 0, 1, 0, 1] and np.allclose(
        centers, [[13 / 4], [10]]
    )
    labels, centers = seeded_kmeans(X, seeds, keep=False)
    assert labels.tolist() == [0, 0, 0, 1, 1, 1] and np.allclose(centers, [[1], [10]])


def test_a_single_group_takes_everybody():
    X, seeds = np.array([[0.0], [2.0], [10.0]]), np.array([0, -1, -1])
    labels, centers = seeded_kmeans(X, seeds)
    assert labels.tolist() == [0, 0, 0] and centers.tolist() == [[4]]


def test_no_rounds_give_the_nearest_first_centers():
    X = np.array([[0.0], [4.0], [5.0], [6.0], [10.0]])
    labels, centers = seeded_kmeans(X, np.array([0, -1, -1, -1, 1]), rounds=0)
    assert labels.tolist() == [0, 0, 0, 1, 1] and centers.tolist() == [[0], [10]]
    labels, _ = seeded_kmeans(X, np.array([0, -1, -1, 0, 1]), rounds=0)
    assert labels.tolist() == [0, 0, 0, 0, 1]


def test_the_labels_belong_to_the_centers():
    rng = np.random.default_rng(0)
    for rounds in (1, 2, 100):
        X = rng.normal(size=(60, 2))
        seeds = np.where(np.arange(60) < 9, np.arange(60) % 3, -1)
        labels, centers = seeded_kmeans(X, seeds, rounds=rounds)
        nearest = [
            min(range(3), key=lambda k: ((x - centers[k]) ** 2).sum()) for x in X
        ]
        assert (
            labels[9:].tolist() == nearest[9:]
            and labels[:9].tolist() == seeds[:9].tolist()
        )
    assert np.allclose(centers, [X[labels == k].mean(axis=0) for k in range(3)])


def test_one_round_moves_the_centers_once():
    X = np.array([[0.0], [1.0], [4.0], [5.5], [12.0]])
    labels, centers = seeded_kmeans(X, np.array([0, -1, -1, -1, 1]), rounds=1)
    assert labels.tolist() == [0, 0, 0, 0, 1] and np.allclose(
        centers, [[10.5 / 4], [12]]
    )


def test_at_the_end_everybody_is_at_the_nearest_center():
    rng = np.random.default_rng(1)
    X = np.vstack([rng.normal(size=(40, 2)) + c for c in ([0, 0], [5, 0], [0, 5])])
    seeds = np.full(120, -1)
    seeds[[0, 1, 40, 41, 80, 81]] = [2, 2, 0, 0, 1, 1]
    labels, centers = seeded_kmeans(X, seeds, keep=False)
    assert np.array_equal(
        labels, ((X[:, None] - centers) ** 2).sum(axis=2).argmin(axis=1)
    )
    assert (labels[:40] == 2).mean() > 0.95 and (labels[40:80] == 0).mean() > 0.95


def test_a_group_that_loses_all_its_points():
    # Both seeds of group 1 are nearer to another center than to their own mean.
    X = np.array([[0.0], [10.0], [-1.0], [11.0], [5.4], [4.6]])
    labels, centers = seeded_kmeans(X, np.array([1, 1, 0, 2, -1, -1]), keep=False)
    assert centers.shape == (3, 1) and np.isfinite(centers).all()


def test_a_group_without_a_seed_is_refused():
    for seeds in ([0, -1, 2], [-1, -1, -1], [1, 1, -1]):
        with pytest.raises(ValueError):
            seeded_kmeans(np.zeros((3, 1)), np.array(seeds))


def test_the_points_and_the_marks_stay():
    X, seeds = np.array([[0.0], [3.0], [9.0]]), np.array([0, -1, 1])
    seeded_kmeans(X, seeds)
    seeded_kmeans(X, seeds, keep=False)
    assert X.tolist() == [[0], [3], [9]] and seeds.tolist() == [0, -1, 1]

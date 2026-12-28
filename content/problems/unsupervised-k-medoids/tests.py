import numpy as np

from _load import load_solution

mod = load_solution(__file__)
medoid, k_medoids = mod.medoid, mod.k_medoids


def distances(X):
    X = np.asarray(X, dtype=float).reshape(len(X), -1)
    return np.sqrt(((X[:, None] - X) ** 2).sum(axis=2))


def test_the_medoid_of_five_numbers():
    got = medoid(distances([1, 2, 3, 4, 1000]), np.arange(5))
    assert got == 2 and type(got) is int


def test_only_the_members_count():
    D = distances([0, 1, 2, 50, 51, 53])
    assert medoid(D, np.array([5, 3, 4])) == 4 and medoid(D, np.array([5])) == 5
    # Among equal ones, the first in the list.
    assert medoid(D, np.array([4, 3])) == 4


def test_an_outlier_can_be_as_far_away_as_it_likes():
    picks = {
        medoid(distances([3, 1, 2, 5, 4, far]), np.arange(6)) for far in (10, 1e4, 1e9)
    }
    assert len(picks) == 1


def test_two_groups_on_a_line():
    labels, medoids = k_medoids(distances([0, 1, 2, 10, 11, 12]), np.array([4, 5]))
    assert labels.tolist() == [0, 0, 0, 1, 1, 1] and medoids.tolist() == [1, 4]


def test_a_table_without_coordinates():
    # Three friends, and three others, with distances that nobody could draw.
    D = np.array(
        [
            [0, 1, 1, 9, 8, 9],
            [1, 0, 3, 9, 9, 9],
            [1, 3, 0, 7, 9, 9],
            [9, 9, 7, 0, 2, 2],
            [8, 9, 9, 2, 0, 5],
            [9, 9, 9, 2, 5, 0],
        ]
    )
    labels, medoids = k_medoids(D, np.array([1, 5]))
    assert labels.tolist() == [0, 0, 0, 1, 1, 1] and medoids.tolist() == [0, 3]


def test_after_the_last_step_nothing_wants_to_change():
    rng = np.random.default_rng(0)
    for seed in range(5):
        D = distances(rng.normal(size=(40, 3)))
        labels, medoids = k_medoids(D, rng.choice(40, size=4, replace=False))
        assert np.array_equal(
            labels, [min(range(4), key=lambda k: row[medoids[k]]) for row in D]
        )
        for k in range(4):
            members = np.flatnonzero(labels == k)
            sums = {i: sum(D[i, j] for j in members) for i in members}
            assert sums[medoids[k]] == min(sums.values())


def test_the_rounds_can_be_limited():
    D = distances([0, 1, 2, 3, 4, 20, 21, 22])
    labels, medoids = k_medoids(D, np.array([0, 1]), rounds=1)
    # In the first round everybody except 0 goes to 1,
    # and the middle of the seven others is 4.
    assert medoids.tolist() == [0, 4] and labels.tolist() == [0, 0, 0, 1, 1, 1, 1, 1]
    labels, medoids = k_medoids(D, np.array([0, 5]), rounds=0)
    assert medoids.tolist() == [0, 5] and labels.tolist() == [0] * 5 + [1] * 3


def test_a_group_without_points_keeps_its_medoid():
    labels, medoids = k_medoids(distances([0, 0, 1, 9]), np.array([0, 1, 3]))
    assert medoids[1] == 1 and 1 not in labels


def test_what_is_passed_in_stays():
    D, start = distances([0, 1, 5, 6, 7]), np.array([0, 1])
    copy = D.copy()
    k_medoids(D, start)
    medoid(D, np.arange(5))
    assert np.array_equal(D, copy) and start.tolist() == [0, 1]

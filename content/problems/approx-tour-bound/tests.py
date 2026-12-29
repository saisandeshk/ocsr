import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
one_tree, tour_bound = mod.one_tree, mod.tour_bound


def between(places):
    return np.linalg.norm(places[:, None] - places, axis=2)


def some_places(n, seed):
    return between(np.random.default_rng(seed).random((n, 2)))


def shortest_trip(dist):
    n = len(dist)
    trips = np.array([(0, *p) for p in itertools.permutations(range(1, n))])
    return dist[trips, np.roll(trips, -1, axis=1)].sum(axis=1).min()


def shortest_one_tree(dist):
    """By trying every set of n - 2 roads among the places 1 … n - 1."""
    n, best = len(dist), (np.inf, None)
    roads = list(itertools.combinations(range(1, n), 2))
    for some in itertools.combinations(roads, n - 2):
        group = list(range(n))
        for i, j in some:
            old, new = group[i], group[j]
            group = [new if g == old else g for g in group]
        if len(set(group[1:])) == 1:
            best = min(best, (sum(dist[r] for r in some), some))
    ends = sorted(range(1, n), key=lambda j: dist[0, j])[:2]
    used = [i for road in best[1] for i in road] + ends + [0, 0]
    return best[0] + dist[0, ends].sum(), np.bincount(used, minlength=n)


def test_three_places_have_only_one_round_trip():
    dist = np.array([[0.0, 3, 4], [3, 0, 5], [4, 5, 0]])
    length, degree = one_tree(dist)
    assert length == 12 and list(degree) == [2, 2, 2]


def test_a_star_by_hand():
    # Places 2, 3, 4 lie around place 1, and 0 far away, closest to 2 and then to 1.
    dist = np.array(
        [
            [0.0, 9, 8, 12, 13],
            [9, 0, 1, 2, 3],
            [8, 1, 0, 6, 5],
            [12, 2, 6, 0, 7],
            [13, 3, 5, 7, 0],
        ]
    )
    length, degree = one_tree(dist)
    assert length == 1 + 2 + 3 + 8 + 9 and list(degree) == [2, 4, 2, 1, 1]


def test_one_trees_agree_with_trying_all_of_them():
    for seed in range(8):
        dist = some_places(6, seed)
        length, degree = one_tree(dist)
        want, roads = shortest_one_tree(dist)
        assert np.isclose(length, want) and np.array_equal(degree, roads)


def test_negative_distances_are_distances_too():
    for seed in range(5):
        toll = np.random.default_rng(seed).normal(size=6)
        dist = some_places(6, seed) + toll[:, None] + toll
        length, degree = one_tree(dist)
        want, roads = shortest_one_tree(dist)
        assert np.isclose(length, want) and np.array_equal(degree, roads)


def test_the_diagonal_means_nothing():
    dist = some_places(7, 3)
    want = one_tree(dist)
    for value in (-5.0, np.inf):
        other = dist.copy()
        np.fill_diagonal(other, value)
        got = one_tree(other)
        assert np.isclose(got[0], want[0]) and np.array_equal(got[1], want[1])


def test_a_single_step_charges_nothing():
    dist = some_places(20, 4)
    assert np.isclose(tour_bound(dist, 1), one_tree(dist)[0])


def test_the_second_step_by_the_formula():
    dist = some_places(9, 5)
    length, degree = one_tree(dist)
    toll = length / 18 * (degree - 2)
    second = one_tree(dist + toll[:, None] + toll)[0] - 2 * toll.sum()
    assert np.isclose(tour_bound(dist, 2), max(length, second))


def test_no_round_trip_is_shorter_than_the_bound():
    ratios = []
    for seed in range(8):
        dist = some_places(8, 10 + seed)
        bound, best = tour_bound(dist, 150), shortest_trip(dist)
        assert bound <= best + 1e-9
        ratios.append(bound / best)
    assert np.mean(ratios) > 0.98


def test_distances_that_are_no_distances_on_a_map():
    # A detour may be shorter here. The bound has to hold all the same.
    rng = np.random.default_rng(6)
    for _ in range(5):
        dist = rng.random((7, 7))
        dist = dist + dist.T
        assert tour_bound(dist, 100) <= shortest_trip(dist) + 1e-9


def test_places_on_a_circle_leave_almost_no_gap():
    # The shortest round trip goes around.
    angle = np.linspace(0, 2 * np.pi, 30, endpoint=False) ** 1.02
    dist = between(np.stack([np.cos(angle), np.sin(angle)], axis=1))
    around = dist[np.arange(30), np.roll(np.arange(30), -1)].sum()
    assert 0.99 * around < tour_bound(dist, 200) <= around + 1e-9


def test_the_tolls_close_most_of_the_gap():
    dist = some_places(60, 7)
    bounds = [tour_bound(dist, steps) for steps in (1, 10, 100)]
    assert bounds == sorted(bounds) and bounds[2] > 1.05 * bounds[0]


def test_the_matrix_stays_as_it_was():
    dist = some_places(10, 8)
    before = dist.copy()
    tour_bound(dist, 5)
    assert np.array_equal(dist, before)

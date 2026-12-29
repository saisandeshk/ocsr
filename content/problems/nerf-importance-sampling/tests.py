import numpy as np

from _load import load_solution

mod = load_solution(__file__)
locate, refine = mod.locate, mod.refine

EDGES = np.array([[2.0, 3, 5, 6, 10]])


def random_rays(seed, rays=4, pieces=6):
    rng = np.random.default_rng(seed)
    edges = np.cumsum(rng.uniform(0.1, 1, size=(rays, pieces + 1)), axis=1)
    return edges, rng.uniform(size=(rays, pieces)), rng


def test_equal_pieces_with_equal_weights_change_nothing():
    edges = np.array([[0.0, 1, 2, 3, 4]])
    u = np.array([[0.0, 0.1, 0.5, 0.9]])
    got = locate(edges, np.ones((1, 4)), u)
    assert got.shape == (1, 4) and np.allclose(got, 4 * u)


def test_a_heavy_piece_gets_most_of_the_places():
    # Running sums 0.1, 0.9, 1: from 0.1 to 0.9 all lies between 3 and 5.
    weights = np.array([[1.0, 8, 0, 1]])
    got = locate(EDGES, weights, np.array([[0.05, 0.1, 0.3, 0.5, 0.95]]))
    assert np.allclose(got, [[2.5, 3, 3.5, 4, 8]])


def test_the_weights_need_not_add_up_to_one():
    weights, u = np.array([[1.0, 8, 0, 1]]), np.array([[0.2, 0.6]])
    assert np.allclose(locate(EDGES, 0.03 * weights, u), locate(EDGES, weights, u))


def test_no_place_lies_in_a_piece_without_weight():
    weights = np.array([[0.0, 1, 0, 1]])
    u = np.array([[0.0, 0.25, 0.5, 0.75, np.nextafter(1, 0)]])
    assert np.allclose(locate(EDGES, weights, u), [[3, 4, 6, 8, 10]])


def test_the_way_back_through_the_running_sum():
    edges, weights, rng = random_rays(0)
    u = rng.random((4, 50))
    got = locate(edges, weights, u)
    for e, w, x, want in zip(edges, weights, got, u):
        sums = np.concatenate([[0], np.cumsum(w)]) / w.sum()
        assert np.allclose(np.interp(x, e, sums), want)


def test_a_ray_without_weight_treats_all_pieces_alike():
    weights = np.array([[0.0, 0, 0, 0], [1.0, 8, 0, 1]])
    u = np.array([[0.125, 0.375, 0.875], [0.05, 0.5, 0.95]])
    got = locate(np.repeat(EDGES, 2, axis=0), weights, u)
    assert np.allclose(got, [[2.5, 4, 8], [2.5, 4, 8]])


def test_the_old_edges_stay_and_the_new_ones_are_sorted_in():
    edges, weights, rng = random_rays(1)
    got = refine(edges, weights, 9, rng)
    assert got.shape == (4, 16) and (np.diff(got, axis=1) >= 0).all()
    assert all(np.isin(e, g).all() for e, g in zip(edges, got))


def test_each_new_place_comes_from_its_own_part_of_the_weight():
    edges, weights, _ = random_rays(2, rays=3)
    got = refine(edges, weights, 5, np.random.default_rng(7))
    u = (np.arange(5) + np.random.default_rng(7).random((3, 5))) / 5
    want = np.sort(np.concatenate([edges, locate(edges, weights, u)], axis=1), axis=1)
    assert np.allclose(got, want)


def test_what_is_passed_in_stays_as_it_was():
    edges, weights, rng = random_rays(3)
    weights[1] = 0
    before = edges.copy(), weights.copy()
    refine(edges, weights, 4, rng)
    assert np.array_equal(edges, before[0]) and np.array_equal(weights, before[1])

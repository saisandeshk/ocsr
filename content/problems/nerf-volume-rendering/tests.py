import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
weights, render = mod.weights, mod.render

BLACK = np.zeros(3)


def ray(seed, rays=3, pieces=7):
    """Random rays with pieces of different lengths."""
    rng = np.random.default_rng(seed)
    edges = 2 + np.cumsum(rng.uniform(0.1, 1, size=(rays, pieces + 1)), axis=1)
    return (
        rng.uniform(0, 2, size=(rays, pieces)),
        rng.uniform(size=(rays, pieces, 3)),
        edges,
    )


def slowly(density, edges):
    """The formula of the page, piece by piece, for one ray."""
    light, out = 1.0, []
    for i, sigma in enumerate(density):
        stopped = 1 - math.exp(-sigma * (edges[i + 1] - edges[i]))
        out.append(light * stopped)
        light *= 1 - stopped
    return out


def test_one_piece_stops_a_part_of_the_light():
    got = weights(np.array([[math.log(2)]]), np.array([[3.0, 4]]))
    assert got.shape == (1, 1) and np.allclose(got, [[0.5]])


def test_the_first_piece_is_not_dimmed_by_itself():
    # Each piece lets one half through.
    got = weights(np.full((1, 3), math.log(2)), np.array([[0.0, 1, 2, 3]]))
    assert np.allclose(got, [[0.5, 0.25, 0.125]])


def test_a_longer_piece_stops_more():
    density, _, edges = ray(0)
    want = [slowly(d, e) for d, e in zip(density, edges)]
    assert np.allclose(weights(density, edges), want)


def test_cutting_a_piece_in_two_changes_nothing():
    whole = weights(np.array([[0.4, 3, 1]]), np.array([[1.0, 2, 4, 5]]))
    parts = weights(np.array([[0.4, 3, 3, 1]]), np.array([[1.0, 2, 2.3, 4, 5]]))
    assert np.allclose(whole[0, [0, 2]], parts[0, [0, 3]])
    assert math.isclose(whole[0, 1], parts[0, 1] + parts[0, 2])


def test_what_is_not_stopped_shows_the_background():
    density, color, edges = ray(1)
    background = np.array([0.2, 0.5, 0.9])
    pixel, _ = render(density, color, edges, background)
    assert pixel.shape == (3, 3)
    for r in range(3):
        w = slowly(density[r], edges[r])
        want = [sum(a * c[k] for a, c in zip(w, color[r])) for k in range(3)]
        want += (1 - sum(w)) * background
        assert np.allclose(pixel[r], want)


def test_a_wall_hides_everything_behind_it():
    color = np.array([[[1.0, 0, 0], [0, 1, 0], [0, 0, 1]]])
    density = np.array([[0.0, 1e6, 1e6]])
    pixel, depth = render(density, color, np.array([[0.0, 1, 2, 3]]), np.ones(3))
    assert np.allclose(pixel, [[0, 1, 0]]) and np.allclose(depth, [1.5])


def test_the_depth_is_a_mean_over_what_was_seen():
    density, color, edges = ray(2)
    _, depth = render(density, color, edges, BLACK)
    assert depth.shape == (3,)
    for r in range(3):
        w = slowly(density[r], edges[r])
        middle = [(a + b) / 2 for a, b in zip(edges[r], edges[r][1:])]
        assert math.isclose(depth[r], sum(map(math.prod, zip(w, middle))) / sum(w))


def test_an_empty_ray_has_the_background_and_no_depth():
    density, color, edges = ray(3, rays=2)
    density[0] = 0
    pixel, depth = render(density, color, edges, np.array([0.1, 0.2, 0.3]))
    assert np.allclose(pixel[0], [0.1, 0.2, 0.3])
    assert np.isnan(depth[0]) and np.isfinite(depth[1])


def test_what_is_passed_in_stays_as_it_was():
    data = [*ray(4), np.ones(3)]
    before = [x.copy() for x in data]
    render(*data)
    assert all(np.array_equal(x, old) for x, old in zip(data, before))

import math
import time

import numpy as np

from _load import load_solution

draw = load_solution(__file__).draw

BLACK = np.zeros(3)
RED, BLUE = np.array([1.0, 0, 0]), np.array([0.0, 0, 1])


def spots(seed, count, height, width, size=2.0):
    rng = np.random.default_rng(seed)
    M = rng.normal(size=(count, 2, 2)) * size
    return (
        rng.uniform([-3, -3], [width + 3, height + 3], size=(count, 2)),
        M @ M.transpose(0, 2, 1) + 0.3 * np.eye(2),
        rng.uniform(size=(count, 3)),
        rng.uniform(0.2, 1, size=count),
        rng.uniform(1, 9, size=count),
    )


def slowly(means, covs, colors, opacity, depth, shape, background):
    """Pixel by pixel, spot by spot."""
    out = np.zeros((*shape, 3))
    order = sorted(range(len(means)), key=lambda i: depth[i])
    for row in range(shape[0]):
        for column in range(shape[1]):
            light = 1.0
            for i in order:
                d = np.array([column, row]) - means[i]
                far = d @ np.linalg.solve(covs[i], d)
                if far <= 9:
                    stops = opacity[i] * math.exp(-far / 2)
                    out[row, column] += light * stops * colors[i]
                    light *= 1 - stops
            out[row, column] += light * background
    return out


def one(x, y, cov, shape, opacity=1.0):
    """The red part of a picture with a single red spot."""
    got = draw(
        np.array([[x, y]], float),
        np.array([cov], float),
        RED[None],
        np.array([opacity]),
        np.array([1.0]),
        shape,
        BLACK,
    )
    assert got.shape == (*shape, 3) and not got[:, :, 1:].any()
    return got[:, :, 0]


def test_without_spots_there_is_only_the_background():
    none = (np.zeros((0, 2)), np.zeros((0, 2, 2)), np.zeros((0, 3)))
    got = draw(*none, np.zeros(0), np.zeros(0), (2, 3), np.array([0.1, 0.2, 0.3]))
    assert got.shape == (2, 3, 3) and np.allclose(got, [0.1, 0.2, 0.3])


def test_a_round_spot_fades_and_ends_at_three_sizes():
    got = one(4, 1, np.eye(2), (3, 9), opacity=0.8)
    want = [0.8 * math.exp(-x * x / 2) if abs(x) <= 3 else 0 for x in range(-4, 5)]
    assert np.allclose(got[1], want)


def test_the_first_number_of_a_place_goes_along_the_row():
    got = one(6, 2, np.diag([4.0, 0.25]), (5, 9))
    assert np.unravel_index(got.argmax(), got.shape) == (2, 6)
    assert (got[2] > 0).sum() == 9 and (got[:, 6] > 0).sum() == 3


def test_a_tilted_spot_leans_the_right_way():
    got = one(4, 4, [[4.0, 3], [3, 4]], (9, 9))
    assert got[6, 6] > 0.5 > 0.05 > got[2, 6]


def test_the_nearest_spot_stands_in_front():
    data = np.array([[1.0, 0], [1, 0]]), np.array([np.eye(2)] * 2)
    both = np.array([RED, BLUE]), np.array([0.8, 0.5])
    got = draw(*data, *both, np.array([2.0, 7]), (1, 3), np.ones(3))
    assert np.allclose(got[0, 1], [0.9, 0.1, 0.2])
    got = draw(*data, *both, np.array([7.0, 2]), (1, 3), np.ones(3))
    assert np.allclose(got[0, 1], [0.5, 0.1, 0.6])


def test_at_equal_depth_the_first_one_stands_in_front():
    data = np.zeros((40, 2)), np.array([np.eye(2)] * 40)
    colors = np.linspace(1, 0, 40)[:, None] * np.ones(3)
    got = draw(*data, colors, np.full(40, 0.5), np.ones(40), (1, 1), BLACK)
    want = sum(0.5 ** (i + 1) * colors[i, 0] for i in range(40))
    assert np.allclose(got, want)


def test_random_spots_agree_with_the_slow_way():
    data, background = spots(0, 25, 11, 17), np.array([0.3, 0.6, 0.1])
    want = slowly(*data, (11, 17), background)
    assert np.allclose(draw(*data, (11, 17), background), want)


def test_a_spot_far_outside_changes_nothing():
    for x, y in ((-50, 3), (60, 3), (4, -50), (4, 60)):
        assert not one(x, y, np.eye(2), (7, 9)).any()


def test_a_spot_beside_the_picture_does_not_hide_those_behind_it():
    alone = one(4, 3, np.eye(2), (7, 9), opacity=0.7)
    for x, y in ((-5, 3), (13, 3), (4, -5), (4, 11)):
        got = draw(
            np.array([[x, y], [4.0, 3]]),
            np.array([np.eye(2)] * 2),
            np.array([BLUE, RED]),
            np.array([1.0, 0.7]),
            np.array([1.0, 2]),
            (7, 9),
            BLACK,
        )
        assert np.allclose(got[:, :, 0], alone) and not got[:, :, 2].any()


def test_thousands_of_small_spots_do_not_touch_every_pixel():
    data = spots(1, 2000, 500, 700)
    begin = time.thread_time()
    draw(*data, (500, 700), BLACK)
    assert time.thread_time() - begin < 2


def test_what_is_passed_in_stays_as_it_was():
    data = [*spots(2, 5, 8, 8)]
    before = [x.copy() for x in data]
    draw(*data, (8, 8), BLACK)
    assert all(np.array_equal(x, old) for x, old in zip(data, before))

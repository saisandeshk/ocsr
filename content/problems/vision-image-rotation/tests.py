import numpy as np

from _load import load_solution

mod = load_solution(__file__)
rotate_forward, rotate_nearest = mod.rotate_forward, mod.rotate_nearest


def some_picture(seed, shape):
    return np.random.default_rng(seed).integers(1, 100, size=shape)


def test_no_turn_changes_nothing():
    img = some_picture(0, (5, 8))
    assert np.array_equal(rotate_nearest(img, 0), img) and np.array_equal(
        rotate_forward(img, 0), img
    )
    assert np.array_equal(rotate_nearest(img, 360), img)


def test_a_quarter_turn_goes_counterclockwise():
    img = np.array([[0, 0, 0], [0, 0, 7], [0, 0, 0]])
    want = np.array([[0, 7, 0], [0, 0, 0], [0, 0, 0]])
    assert np.array_equal(rotate_nearest(img, 90), want) and np.array_equal(
        rotate_forward(img, 90), want
    )


def test_quarter_turns_agree_with_numpy():
    for size in (6, 7):
        img = some_picture(size, (size, size))
        for times in (1, 2, 3, -1):
            assert np.array_equal(rotate_nearest(img, 90 * times), np.rot90(img, times))
            assert np.array_equal(rotate_forward(img, 90 * times), np.rot90(img, times))


def test_half_a_turn_of_a_picture_that_is_no_square():
    img = some_picture(1, (4, 9))
    assert np.array_equal(rotate_nearest(img, 180), img[::-1, ::-1])


def test_every_new_place_has_the_value_of_its_old_one():
    img = some_picture(2, (12, 17))
    a = np.radians(37)
    back = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    got, middle = rotate_nearest(img, 37), np.array([5.5, 8.0])
    for place in np.ndindex(12, 17):
        y, x = np.rint(back @ (place - middle) + middle).astype(int)
        assert got[place] == (img[y, x] if 0 <= y < 12 and 0 <= x < 17 else 0)


def test_only_the_forward_way_has_holes():
    ones = np.ones((61, 61), dtype=int)
    middle = np.s_[20:41, 20:41]
    assert np.all(rotate_nearest(ones, 45)[middle] == 1)
    assert 0.1 < np.mean(rotate_forward(ones, 45)[middle] == 0) < 0.25


def test_the_forward_way_puts_pixels_where_they_land():
    img = some_picture(3, (10, 13))
    a, landed = np.radians(-52), {}
    turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    for place in np.ndindex(10, 13):
        y, x = np.rint(turn @ (np.array(place) - [4.5, 6]) + [4.5, 6]).astype(int)
        landed.setdefault((y, x), []).append(img[place])
    got = rotate_forward(img, -52)
    for place in np.ndindex(10, 13):
        assert got[place] in landed.get(place, [0])


def test_corners_get_lost_and_the_type_stays():
    img = np.full((9, 9), 200, dtype=np.uint8)
    got = rotate_nearest(img, 45)
    assert (
        got.dtype == np.uint8
        and got.shape == (9, 9)
        and got[0, 0] == 0
        and got[4, 4] == 200
    )
    assert rotate_forward(img, 45).dtype == np.uint8 and np.all(img == 200)

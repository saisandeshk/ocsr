import numpy as np

from _load import load_solution

mod = load_solution(__file__)
label_components, measure = mod.label_components, mod.measure


def picture(*rows):
    return np.array([[int(c == "#") for c in row] for row in rows])


def test_numbers_follow_the_first_pixels():
    labels, count = label_components(picture("..#.#", "###.#", ".....", "#...."))
    assert count == 3 and np.array_equal(
        labels, [[0, 0, 1, 0, 2], [1, 1, 1, 0, 2], [0] * 5, [3, 0, 0, 0, 0]]
    )


def test_corners_join_only_with_eight_neighbors():
    mask = picture("#..#", ".##.", "#..#")
    assert label_components(mask)[1] == 5
    labels, count = label_components(mask, neighbors=8)
    assert count == 1 and np.array_equal(labels, mask)


def test_two_arms_that_meet_below_are_one_thing():
    labels, count = label_components(picture("#.#.#", "#.#.#", "#####"))
    assert count == 1 and labels.max() == 1


def test_nothing_and_everything():
    labels, count = label_components(np.zeros((3, 4), int))
    areas, centers, boxes = measure(labels, count)
    assert count == 0 and not labels.any()
    assert areas.shape == (0,) and centers.shape == (0, 2) and boxes.shape == (0, 4)
    assert label_components(np.ones((3, 4), int))[1] == 1


def test_a_long_snake_is_one_thing():
    mask = np.ones((400, 401), int)
    mask[1::4, :-1], mask[3::4, 1:] = 0, 0
    labels, count = label_components(mask)
    assert count == 1 and np.array_equal(labels, mask)


def test_area_center_and_box_by_hand():
    labels, count = label_components(picture("....#", "##..#", "#...#"))
    areas, centers, boxes = measure(labels, count)
    assert np.array_equal(areas, [3, 3]) and np.allclose(
        centers, [[1, 4], [4 / 3, 1 / 3]]
    )
    assert np.array_equal(boxes, [[0, 4, 2, 4], [1, 0, 2, 1]])


def test_neighbors_agree_with_a_check_of_all_pairs():
    mask = (np.random.default_rng(0).random((8, 9)) < 0.45).astype(int)
    for neighbors in (4, 8):
        labels, count = label_components(mask, neighbors)
        assert np.array_equal(labels > 0, mask == 1) and set(labels[mask == 1]) == set(
            range(1, count + 1)
        )
        # Spread the smallest number over touching pixels until nothing changes.
        places = np.argwhere(mask)
        gap = np.abs(places[:, None] - places[None])
        touch = gap.sum(axis=2) <= 1 if neighbors == 4 else gap.max(axis=2) <= 1
        group = np.arange(len(places))
        for _ in places:
            group = np.where(touch, group, len(places)).min(axis=1)
        names, want = np.unique(group, return_inverse=True)
        assert len(names) == count and np.array_equal(labels[mask == 1] - 1, want)


def test_the_measures_agree_with_a_loop_over_the_things():
    mask = (np.random.default_rng(1).random((30, 40)) < 0.5).astype(int)
    labels, count = label_components(mask)
    areas, centers, boxes = measure(labels, count)
    for i in range(count):
        r, c = np.nonzero(labels == i + 1)
        assert areas[i] == len(r) and np.allclose(centers[i], [r.mean(), c.mean()])
        assert np.array_equal(boxes[i], [r.min(), c.min(), r.max(), c.max()])

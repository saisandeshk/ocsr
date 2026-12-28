import warnings

import numpy as np

from _load import load_solution

box_iou = load_solution(__file__).box_iou


def painted(a, b, size=20):
    """The same, by painting both boxes on squared paper and counting."""
    out = np.zeros((len(a), len(b)))
    for i, p in enumerate(a):
        for j, q in enumerate(b):
            one, two = np.zeros((size, size), bool), np.zeros((size, size), bool)
            one[p[1] : p[3], p[0] : p[2]] = True
            two[q[1] : q[3], q[0] : q[2]] = True
            out[i, j] = (one & two).sum() / max((one | two).sum(), 1)
    return out


def random_boxes(rng, n):
    corner = rng.integers(0, 12, size=(n, 2))
    return np.concatenate([corner, corner + rng.integers(1, 9, size=(n, 2))], axis=1)


def test_equal_boxes_agree_completely():
    box = np.array([[3.0, 4.0, 10.0, 6.0]])
    assert np.allclose(box_iou(box, box), [[1.0]])


def test_an_overlap_that_can_be_counted():
    # They share 1 x 2 = 2. The areas are 3 x 2 = 6 and 2 x 4 = 8, so the union is 12.
    got = box_iou(np.array([[0, 0, 3, 2]]), np.array([[2, 0, 4, 4]]))
    assert np.allclose(got, [[2 / 12]])


def test_a_box_inside_another_gives_the_share_of_the_areas():
    assert np.allclose(
        box_iou(np.array([[0, 0, 10, 10]]), np.array([[4, 4, 6, 9]])), [[0.1]]
    )


def test_boxes_that_lie_apart_share_nothing():
    a = np.array([[0.0, 0.0, 4.0, 4.0]])
    # To the right, below, and both: there, two negative lengths have
    # a positive product.
    b = np.array([[6.0, 0.0, 9.0, 4.0], [0.0, 7.0, 4.0, 9.0], [6.0, 7.0, 9.0, 9.0]])
    assert np.array_equal(box_iou(a, b), np.zeros((1, 3)))
    assert np.array_equal(box_iou(b, a), np.zeros((3, 1)))


def test_boxes_that_only_touch_share_nothing():
    assert np.array_equal(
        box_iou(np.array([[0, 0, 4, 4]]), np.array([[4, 0, 8, 4], [4, 4, 5, 5]])),
        [[0, 0]],
    )


def test_every_box_with_every_other_as_on_squared_paper():
    rng = np.random.default_rng(0)
    a, b = random_boxes(rng, 7), random_boxes(rng, 11)
    got = box_iou(a, b)
    assert got.shape == (7, 11) and np.allclose(got, painted(a, b))


def test_the_size_of_the_image_does_not_matter():
    rng = np.random.default_rng(1)
    a, b = random_boxes(rng, 5).astype(float), random_boxes(rng, 4).astype(float)
    assert np.allclose(box_iou(a, b), box_iou(a * 0.01, b * 0.01))


def test_boxes_without_area_give_zero_and_no_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        a = np.array([[2.0, 2.0, 2.0, 2.0], [0.0, 0.0, 4.0, 4.0]])
        assert np.array_equal(box_iou(a, a), [[0.0, 0.0], [0.0, 1.0]])


def test_no_boxes_give_an_empty_table():
    some = np.array([[0.0, 0.0, 1.0, 1.0]] * 3)
    assert box_iou(np.zeros((0, 4)), some).shape == (0, 3) and box_iou(
        some, np.zeros((0, 4))
    ).shape == (3, 0)


def test_the_boxes_stay_as_they_were():
    rng = np.random.default_rng(2)
    a, b = random_boxes(rng, 3).astype(float), random_boxes(rng, 3).astype(float)
    a0, b0 = a.copy(), b.copy()
    box_iou(a, b)
    assert np.array_equal(a, a0) and np.array_equal(b, b0)

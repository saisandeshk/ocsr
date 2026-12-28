import numpy as np

from _load import load_solution

mod = load_solution(__file__)
nms, nms_per_class = mod.nms, mod.nms_per_class


def iou(p, q):
    w = max(min(p[2], q[2]) - max(p[0], q[0]), 0)
    h = max(min(p[3], q[3]) - max(p[1], q[1]), 0)
    return (
        w * h / ((p[2] - p[0]) * (p[3] - p[1]) + (q[2] - q[0]) * (q[3] - q[1]) - w * h)
    )


def by_hand(boxes, scores, thresh):
    """The same, with the rule read aloud: keep a box unless a kept one overlaps it."""
    keep = []
    for i in sorted(range(len(boxes)), key=lambda i: (-scores[i], i)):
        if all(iou(boxes[k], boxes[i]) <= thresh for k in keep):
            keep.append(i)
    return keep


def crowd(seed, n):
    rng = np.random.default_rng(seed)
    corner = rng.uniform(0, 30, size=(n, 2))
    boxes = np.concatenate([corner, corner + rng.uniform(5, 15, size=(n, 2))], axis=1)
    return boxes, rng.permutation(n) / n, rng


ROW = np.array([[0.0, 0.0, 10.0, 10.0], [4.0, 0.0, 14.0, 10.0], [8.0, 0.0, 18.0, 10.0]])


def test_of_equal_boxes_the_best_one_stays():
    boxes = np.array([[0.0, 0.0, 5.0, 5.0]] * 3)
    assert nms(boxes, np.array([0.2, 0.9, 0.5]), 0.5) == [1]


def test_boxes_far_apart_all_stay_and_the_best_comes_first():
    boxes = np.array(
        [[0.0, 0.0, 5.0, 5.0], [20.0, 0.0, 25.0, 5.0], [40.0, 0.0, 45.0, 5.0]]
    )
    assert nms(boxes, np.array([0.2, 0.9, 0.5]), 0.5) == [1, 2, 0]


def test_a_box_that_is_gone_throws_nobody_out():
    assert nms(ROW, np.array([0.9, 0.8, 0.7]), 0.4) == [0, 2]
    # Now the one in the middle is the best, and both others go.
    assert nms(ROW, np.array([0.8, 0.9, 0.7]), 0.4) == [1]


def test_an_overlap_of_exactly_the_threshold_is_allowed():
    boxes = np.array([[0.0, 0.0, 4.0, 4.0], [0.0, 0.0, 4.0, 2.0]])  # IoU 0.5
    assert nms(boxes, np.array([0.9, 0.8]), 0.5) == [0, 1]
    assert nms(boxes, np.array([0.9, 0.8]), 0.49) == [0]


def test_equal_scores_go_by_the_lower_index():
    assert nms(ROW, np.array([0.5, 0.5, 0.5]), 0.4) == [0, 2]
    assert nms(ROW[::-1], np.array([0.5, 0.5, 0.5]), 0.05) == [0]


def test_a_crowd_of_boxes_as_by_the_rule():
    for seed in range(5):
        boxes, scores, _ = crowd(seed, 60)
        for thresh in (0.1, 0.3, 0.6):
            assert nms(boxes, scores, thresh) == by_hand(boxes, scores, thresh)


def test_other_classes_do_not_throw_each_other_out():
    same = np.array([[0.0, 0.0, 5.0, 5.0]] * 4)
    scores = np.array([0.3, 0.9, 0.5, 0.7])
    assert nms_per_class(same, scores, np.array([7, 2, 7, 2]), 0.5) == [1, 2]


def test_the_classes_come_together_with_the_best_one_first():
    for seed in range(4):
        boxes, scores, rng = crowd(seed, 50)
        classes = rng.integers(0, 3, size=50)
        want = []
        for c in range(3):
            own = np.flatnonzero(classes == c)
            want += [int(own[i]) for i in by_hand(boxes[own], scores[own], 0.2)]
        assert nms_per_class(boxes, scores, classes, 0.2) == sorted(
            want, key=lambda i: -scores[i]
        )


def test_without_boxes_the_lists_are_empty():
    none, no = np.zeros((0, 4)), np.zeros(0)
    assert (
        nms(none, no, 0.5) == []
        and nms_per_class(none, no, np.zeros(0, int), 0.5) == []
    )


def test_plain_numbers_come_back_and_the_input_stays():
    boxes, scores, _ = crowd(9, 20)
    before = boxes.copy(), scores.copy()
    got = nms(boxes, scores, 0.3) + nms_per_class(boxes, scores, np.arange(20) % 2, 0.3)
    assert {type(i) for i in got} == {int}
    assert np.array_equal(boxes, before[0]) and np.array_equal(scores, before[1])

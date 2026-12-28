import numpy as np

from _load import load_solution

mod = load_solution(__file__)
mark_hits, average_precision = mod.mark_hits, mod.average_precision


def bars(*spans):
    """Boxes of height 1 from one place to another."""
    return np.array([[a, 0.0, b, 1.0] for a, b in spans])


def falling(n):
    return np.linspace(0.9, 0.1, n)


def test_each_box_on_its_own_object_is_a_hit():
    got = mark_hits(
        bars((0, 10), (20, 30), (50, 60)), falling(3), bars((21, 30), (0, 9))
    )
    assert got.dtype == bool and got.tolist() == [True, True, False]


def test_the_second_box_on_an_object_is_a_false_alarm():
    # The one with the higher score takes the object, though the other one lies better.
    assert mark_hits(
        bars((0, 10), (0, 8)), np.array([0.5, 0.9]), bars((0, 10))
    ).tolist() == [False, True]


def test_the_threshold_itself_is_enough():
    boxes, gt = bars((0, 5), (20, 24.9)), bars((0, 10), (20, 30))
    assert mark_hits(boxes, falling(2), gt).tolist() == [True, False]
    assert mark_hits(boxes, falling(2), gt, iou_thresh=0.4).tolist() == [True, True]


def test_no_second_choice_if_the_best_object_is_taken():
    # The second box overlaps the first object by 0.9 and the other one by 0.5.
    gt = bars((0, 10), (0, 5))
    assert mark_hits(bars((0, 10), (0, 9)), falling(2), gt).tolist() == [True, False]


def test_equal_scores_go_in_the_order_of_the_list():
    assert mark_hits(
        bars((0, 9), (0, 10)), np.array([0.5, 0.5]), bars((0, 10))
    ).tolist() == [True, False]


def test_no_objects_or_no_boxes_make_no_hits():
    assert mark_hits(bars((0, 1), (2, 3)), falling(2), np.zeros((0, 4))).tolist() == [
        False,
        False,
    ]
    assert mark_hits(np.zeros((0, 4)), np.zeros(0), bars((0, 1))).shape == (0,)
    assert average_precision(np.zeros(0), np.zeros(0, bool), 3) == 0.0


def test_all_found_and_nothing_wrong_is_one():
    assert average_precision(falling(4), np.array([True] * 4), 4) == 1.0
    assert average_precision(falling(4), np.array([False] * 4), 4) == 0.0


def test_an_object_that_is_missing_lowers_the_result():
    assert np.isclose(average_precision(falling(2), np.array([True, True]), 5), 0.4)


def test_the_teeth_are_filled():
    # Precision 1, 1/2, 2/3, 3/4: the second hit gets 3/4 from further down,
    # not its own 2/3.
    got = average_precision(falling(4), np.array([True, False, True, True]), 3)
    assert np.isclose(got, (1 + 3 / 4 + 3 / 4) / 3)


def test_the_scores_give_the_order_and_not_the_list():
    scores, hits = np.array([0.1, 0.9, 0.5, 0.7]), np.array([True, False, True, True])
    # Sorted: no, yes, yes, yes. Precision 0, 1/2, 2/3, 3/4.
    assert np.isclose(average_precision(scores, hits, 4), 3 * (3 / 4) / 4)


def test_wrong_boxes_below_the_last_hit_cost_nothing():
    hits = np.array([True, False, True] + [False] * 50)
    assert np.isclose(
        average_precision(falling(53), hits, 2),
        average_precision(falling(53)[:3], hits[:3], 2),
    )


def test_the_area_as_with_small_steps_of_recall():
    rng = np.random.default_rng(0)
    scores, hits = rng.permutation(60) / 60, rng.random(60) < 0.4
    n_gt = int(hits.sum()) + 7
    order = sorted(range(60), key=lambda i: -scores[i])
    points = []
    for k in range(1, 61):
        found = sum(hits[i] for i in order[:k])
        points.append((found / n_gt, found / k))
    # The best precision at each level of recall that is asked for,
    # at the middle of each step.
    want = np.mean(
        [
            max([p for r, p in points if r >= (j + 0.5) / n_gt], default=0)
            for j in range(n_gt)
        ]
    )
    before = scores.copy(), hits.copy()
    assert np.isclose(average_precision(scores, hits, n_gt), want)
    assert np.array_equal(scores, before[0]) and np.array_equal(hits, before[1])

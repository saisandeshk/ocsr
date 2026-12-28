import numpy as np

from _load import load_solution

match_anchors = load_solution(__file__).match_anchors


def bars(*widths):
    """Boxes that begin at 0 and have the height 1.

    The IoU of two of them is the smaller width by the larger one.
    """
    return np.array([[0.0, 0.0, w, 1.0] for w in widths])


def test_three_rules_for_one_object():
    # IoU 1.0, 0.8, 0.5 and 0.2 with the object.
    got = match_anchors(bars(10, 8, 5, 2), bars(10), 0.7, 0.3)
    assert got.tolist() == [0, 0, -2, -1] and np.issubdtype(got.dtype, np.integer)


def test_exactly_on_the_thresholds():
    # 0.75 is enough to learn. 0.25 is not below 0.25, so it is left out.
    assert match_anchors(bars(100, 75, 25, 24), bars(100), 0.75, 0.25).tolist() == [
        0,
        0,
        -2,
        -1,
    ]


def test_an_anchor_learns_the_object_that_it_overlaps_most():
    anchors = np.array([[0.0, 0, 10, 10], [1.0, 0, 11, 10], [19.0, 0, 29, 10]])
    gt = np.array([[20.0, 0, 30, 10], [2.0, 0, 12, 10], [0.0, 0, 10, 10]])
    assert match_anchors(anchors, gt, 0.6, 0.3).tolist() == [2, 1, 0]


def test_an_object_claims_its_best_anchor_below_every_threshold():
    # The best IoU is 0.25: it would be background, and is claimed.
    assert match_anchors(bars(25, 20, 10), bars(100), 0.7, 0.3).tolist() == [0, -1, -1]


def test_a_claim_overrules_another_object():
    # Anchor 0 overlaps object 0 by 0.8, and no anchor is better for object 1.
    anchors, gt = bars(8, 9.9), bars(10, 4)
    assert match_anchors(anchors, gt, 0.7, 0.3).tolist() == [1, 0]


def test_an_object_that_nobody_touches_claims_none():
    gt = np.array([[50.0, 50.0, 60.0, 60.0], [0.0, 0.0, 10.0, 1.0]])
    assert match_anchors(bars(2, 10), gt, 0.7, 0.3).tolist() == [-1, 1]


def test_equal_overlaps_go_to_the_lower_index():
    # Both objects are the same, and so are the first two anchors.
    # Object 1 claims anchor 0 after object 0.
    got = match_anchors(bars(10, 10, 9), bars(10, 10), 0.7, 0.3)
    assert got.tolist() == [1, 0, 0]


def test_without_objects_all_is_background():
    assert match_anchors(bars(1, 2, 3), np.zeros((0, 4)), 0.7, 0.3).tolist() == [
        -1,
        -1,
        -1,
    ]


def test_many_anchors_as_with_loops():
    rng = np.random.default_rng(0)

    def boxes(n):
        corner = rng.uniform(0, 40, size=(n, 2))
        return np.concatenate(
            [corner, corner + rng.uniform(8, 25, size=(n, 2))], axis=1
        )

    def iou(p, q):
        w, h = (max(min(p[k + 2], q[k + 2]) - max(p[k], q[k]), 0) for k in (0, 1))
        return (
            w
            * h
            / ((p[2] - p[0]) * (p[3] - p[1]) + (q[2] - q[0]) * (q[3] - q[1]) - w * h)
        )

    anchors, gt = boxes(80), boxes(6)
    before = anchors.copy(), gt.copy()
    want = []
    for a in anchors:
        all_iou = [iou(a, g) for g in gt]
        top = max(all_iou)
        want.append(all_iou.index(top) if top >= 0.4 else -1 if top < 0.2 else -2)
    for g, box in enumerate(gt):
        all_iou = [iou(a, box) for a in anchors]
        want[all_iou.index(max(all_iou))] = g
    assert match_anchors(anchors, gt, 0.4, 0.2).tolist() == want
    assert np.array_equal(anchors, before[0]) and np.array_equal(gt, before[1])

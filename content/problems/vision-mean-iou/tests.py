import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
confusion_matrix, mean_iou = mod.confusion_matrix, mod.mean_iou


def test_rows_are_true_and_columns_are_predicted():
    target, pred = np.array([[0, 0, 1], [2, 2, 2]]), np.array([[0, 1, 1], [2, 0, 0]])
    assert np.array_equal(
        confusion_matrix(pred, target, 3), [[1, 1, 0], [0, 1, 0], [2, 0, 1]]
    )


def test_the_table_agrees_with_counting_each_pair():
    rng = np.random.default_rng(0)
    pred, target = rng.integers(0, 5, size=(2, 3, 11, 7))
    want = [[((target == a) & (pred == b)).sum() for b in range(6)] for a in range(6)]
    got = confusion_matrix(pred, target, 6)
    assert np.array_equal(got, want) and np.issubdtype(got.dtype, np.integer)


def test_many_classes_in_small_numbers():
    target = np.array([[149, 100, 3]], np.uint8)
    pred = np.array([[149, 2, 148]], np.uint8)
    conf = confusion_matrix(pred, target, 150)
    assert conf.sum() == 3 and conf[149, 149] == conf[100, 2] == conf[3, 148] == 1


def test_pixels_without_a_label_do_not_count():
    target, pred = (
        np.array([[0, 255, 1, 255]], np.uint8),
        np.array([[0, 1, 1, 0]], np.uint8),
    )
    assert np.array_equal(confusion_matrix(pred, target, 2), [[1, 0], [0, 1]])


def test_the_iou_agrees_with_sets_of_pixels():
    rng = np.random.default_rng(1)
    pred, target = rng.integers(0, 4, size=(2, 20, 20))
    mean, each = mean_iou(confusion_matrix(pred, target, 4))
    want = [
        ((pred == c) & (target == c)).sum() / ((pred == c) | (target == c)).sum()
        for c in range(4)
    ]
    assert each.shape == (4,) and np.allclose(each, want)
    assert isinstance(mean, float) and np.isclose(mean, np.mean(want))


def test_an_absent_class_is_left_out_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        mean, each = mean_iou(np.array([[3, 1, 0], [0, 4, 0], [0, 0, 0]]))
    assert (
        np.allclose(each[:2], [3 / 4, 4 / 5])
        and np.isnan(each[2])
        and np.isclose(mean, 0.775)
    )


def test_a_class_that_was_missed_or_made_up_has_zero():
    mean, each = mean_iou(np.array([[6, 0, 2], [2, 0, 0], [0, 0, 0]]))
    assert np.allclose(each, [0.6, 0, 0]) and np.isclose(mean, 0.2)


def test_a_perfect_map_has_one_and_a_swapped_one_zero():
    target = np.random.default_rng(2).integers(0, 2, size=(9, 9))
    assert mean_iou(confusion_matrix(target, target, 2))[0] == 1
    assert mean_iou(confusion_matrix(1 - target, target, 2))[0] == 0

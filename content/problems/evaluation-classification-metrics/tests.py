import numpy as np

from _load import load_solution

_module = load_solution(__file__)
precision_recall_f1 = _module.precision_recall_f1
roc_curve = _module.roc_curve
auc = _module.auc

LABELS = np.array([1, 0, 1, 0, 0])
SCORES = np.array([0.9, 0.6, 0.4, 0.4, 0.1])


def area(labels, scores):
    fpr, tpr, _ = roc_curve(labels, scores)
    return auc(fpr, tpr)


def test_precision_and_recall_by_hand():
    # Three alarms, two of them right. Four real cases, two of them found.
    got = precision_recall_f1(
        np.array([1, 1, 0, 1, 1, 0]), np.array([1, 1, 1, 0, 0, 0])
    )
    assert np.allclose(got, [2 / 3, 2 / 4, 4 / 7])


def test_who_never_raises_an_alarm_has_0():
    assert precision_recall_f1(np.array([1, 0]), np.array([0, 0])) == (0.0, 0.0, 0.0)


def test_alarms_without_a_single_case():
    assert precision_recall_f1(np.array([0, 0]), np.array([1, 0])) == (0.0, 0.0, 0.0)


def test_who_always_raises_an_alarm_finds_all():
    got = precision_recall_f1(np.array([1, 0, 0, 0]), np.ones(4, dtype=int))
    assert np.allclose(got, [0.25, 1.0, 0.4]) and all(type(x) is float for x in got)


def test_the_points_of_the_curve():
    fpr, tpr, thresholds = roc_curve(LABELS, SCORES)
    assert np.array_equal(thresholds, [np.inf, 0.9, 0.6, 0.4, 0.1])
    assert np.allclose(fpr, [0, 0, 1 / 3, 2 / 3, 1]) and np.allclose(
        tpr, [0, 0.5, 0.5, 1, 1]
    )


def test_equal_scores_give_one_point():
    fpr, tpr, thresholds = roc_curve(np.array([1, 0, 1, 0]), np.full(4, 0.5))
    assert np.array_equal(thresholds, [np.inf, 0.5])
    assert np.allclose(fpr, [0, 1]) and np.allclose(tpr, [0, 1])


def test_a_perfect_order_and_the_opposite():
    y = np.array([0, 1, 0, 1, 1])
    assert np.isclose(area(y, y * 1.0), 1.0) and np.isclose(area(y, -1.0 * y), 0.0)


def test_who_knows_nothing_has_one_half():
    assert np.isclose(area(np.array([1, 0, 1, 0, 0]), np.zeros(5)), 0.5)


def test_the_area_is_the_chance_to_order_a_pair_right():
    rng = np.random.default_rng(0)
    for _ in range(10):
        y = np.append(rng.integers(0, 2, size=30), [0, 1])
        s = rng.integers(0, 8, size=32) / 8 + 0.1 * y  # many equal scores
        a, b = s[y == 1][:, None], s[y == 0]
        assert np.isclose(area(y, s), np.mean((a > b) + 0.5 * (a == b)))


def test_only_one_kind_of_people():
    fpr, tpr, _ = roc_curve(np.array([1, 1]), np.array([0.2, 0.7]))
    assert np.allclose(fpr, 0) and np.allclose(tpr, [0, 0.5, 1])
    fpr, tpr, _ = roc_curve(np.array([0, 0]), np.array([0.2, 0.7]))
    assert np.allclose(fpr, [0, 0.5, 1]) and np.allclose(tpr, 0)


def test_the_scores_are_left_as_they_were():
    y, s = LABELS.copy(), SCORES.copy()
    roc_curve(y, s)
    assert np.array_equal(y, LABELS) and np.array_equal(s, SCORES)

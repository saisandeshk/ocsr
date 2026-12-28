import warnings

import numpy as np

from _load import load_solution

averages = load_solution(__file__).averages


import numpy as np
import pytest


def slow(y, p):
    f1, recall, count = {}, {}, {}
    for k in {*y, *p}:
        tp = sum(a == k and b == k for a, b in zip(y, p))
        fp = sum(a != k and b == k for a, b in zip(y, p))
        fn = sum(a == k and b != k for a, b in zip(y, p))
        f1[k], count[k] = 2 * tp / (2 * tp + fp + fn), tp + fn
        if tp + fn:
            recall[k] = tp / (tp + fn)
    return {
        "micro": sum(a == b for a, b in zip(y, p)) / len(y),
        "macro": sum(f1.values()) / len(f1),
        "weighted": sum(f1[k] * count[k] for k in f1) / len(y),
        "balanced": sum(recall.values()) / len(recall),
    }


def test_three_classes_by_hand():
    y, p = np.array([0, 0, 0, 1, 1, 2]), np.array([0, 0, 1, 1, 2, 2])
    # F1: 4/5, 2/4 and 2/3. Recall: 2/3, 1/2 and 1.
    got = averages(y, p)
    assert got == pytest.approx(
        {
            "micro": 4 / 6,
            "macro": (0.8 + 0.5 + 2 / 3) / 3,
            "weighted": (2.4 + 1 + 2 / 3) / 6,
            "balanced": 13 / 18,
        }
    )
    assert all(type(v) is float for v in got.values())


def test_all_right_gives_one_everywhere():
    y = np.array(["b", "a", "b", "c"])
    assert averages(y, y.copy()) == {
        "micro": 1,
        "macro": 1,
        "weighted": 1,
        "balanced": 1,
    }


def test_whoever_always_says_the_same():
    y = np.repeat([0, 1, 2, 3], [70, 20, 9, 1])
    got = averages(y, np.zeros(100, dtype=int))
    assert got["micro"] == pytest.approx(0.7) and got["balanced"] == pytest.approx(0.25)
    assert got["macro"] == pytest.approx(140 / 170 / 4)


def test_random_labels_agree_with_loops():
    rng = np.random.default_rng(0)
    for k in (2, 3, 7):
        y, p = rng.integers(0, k, size=(2, 40)).tolist()
        assert averages(np.array(y), np.array(p)) == pytest.approx(slow(y, p))


def test_a_class_that_only_the_model_knows():
    # Class 9 has no true row. It pulls the macro F1 down, and has no recall.
    got = averages(np.array([1, 1]), np.array([1, 9]))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        averages(np.array([1, 1]), np.array([1, 9]))
    assert got == pytest.approx(
        {"micro": 0.5, "macro": 1 / 3, "weighted": 2 / 3, "balanced": 0.5}
    )


def test_micro_is_the_share_of_right_answers():
    rng = np.random.default_rng(1)
    y, p = rng.integers(0, 5, size=(2, 200))
    assert averages(y, p)["micro"] == pytest.approx((y == p).mean())


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(2)
    y = rng.choice(4, size=300, p=[0.7, 0.2, 0.08, 0.02])
    p = np.where(rng.random(300) < 0.6, y, rng.integers(0, 4, size=300))
    got = averages(y, p)
    for name in ("micro", "macro", "weighted"):
        assert got[name] == pytest.approx(metrics.f1_score(y, p, average=name))
    assert got["balanced"] == pytest.approx(metrics.balanced_accuracy_score(y, p))


def test_the_labels_stay_as_they_are():
    y, p = np.array([1, 0]), np.array([0, 0])
    averages(y, p)
    assert y.tolist() == [1, 0] and p.tolist() == [0, 0]

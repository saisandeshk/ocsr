import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
f_beta, best_cut = mod.f_beta, mod.best_cut


import numpy as np
import pytest


def counts(tp, fn, fp, tn=0):
    return np.repeat([1, 1, 0, 0], [tp, fn, fp, tn]), np.repeat(
        [1, 0, 1, 0], [tp, fn, fp, tn]
    )


def test_beta_one_is_the_ordinary_f1():
    # Precision 3/5, recall 3/4.
    got = f_beta(*counts(3, 1, 2), 1.0)
    assert got == pytest.approx(2 * 0.6 * 0.75 / 1.35) and type(got) is float


def test_the_formula_with_precision_and_recall():
    for tp, fn, fp in ((3, 1, 2), (10, 40, 5), (7, 0, 90)):
        P, R = tp / (tp + fp), tp / (tp + fn)
        for beta in (0.3, 2.0, 5.0):
            assert f_beta(*counts(tp, fn, fp, 11), beta) == pytest.approx(
                (1 + beta**2) * P * R / (beta**2 * P + R)
            )


def test_with_beta_two_a_miss_is_worth_four_false_alarms():
    assert f_beta(*counts(5, 1, 0), 2.0) == pytest.approx(f_beta(*counts(5, 0, 4), 2.0))
    assert f_beta(*counts(5, 0, 1), 0.5) == pytest.approx(f_beta(*counts(5, 4, 0), 0.5))


def test_no_hit_is_zero_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for tp, fn, fp, tn in ((0, 3, 0, 4), (0, 0, 2, 4), (0, 2, 2, 0), (0, 0, 0, 5)):
            assert f_beta(*counts(tp, fn, fp, tn), 1.5) == 0


def test_a_beta_of_zero_or_less_is_refused():
    for beta in (0, -1):
        with pytest.raises(ValueError):
            f_beta(*counts(1, 1, 1), beta)


def test_the_best_cut_on_a_few_rows():
    labels, scores = (
        np.array([1, 0, 1, 0, 0, 0, 1]),
        np.array([0.9, 0.8, 0.7, 0.4, 0.3, 0.25, 0.2]),
    )
    # Careful: only 0.9. Greedy for finds: everything.
    assert (
        best_cut(labels, scores, 0.1)[0] == 0.9
        and best_cut(labels, scores, 5.0)[0] == 0.2
    )
    cut, value = best_cut(labels, scores, 1.0)
    assert (cut, value) == pytest.approx((0.7, 4 / 6))


def test_no_other_cut_is_better():
    rng = np.random.default_rng(0)
    labels = (rng.random(60) < 0.3).astype(int)
    scores = np.round(rng.normal(size=60) + labels, 1)
    for beta in (0.5, 3.0):
        cut, value = best_cut(labels, scores, beta)
        assert value == pytest.approx(f_beta(labels, (scores >= cut).astype(int), beta))
        assert value == pytest.approx(
            max(f_beta(labels, (scores >= t).astype(int), beta) for t in scores)
        )


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(1)
    labels, predictions = (rng.random((2, 200)) < 0.4).astype(int)
    assert f_beta(labels, predictions, 1.7) == pytest.approx(
        metrics.fbeta_score(labels, predictions, beta=1.7)
    )


def test_what_is_passed_in_stays():
    labels, scores = np.array([0, 1, 1]), np.array([0.3, 0.2, 0.9])
    best_cut(labels, scores, 2.0)
    assert labels.tolist() == [0, 1, 1] and scores.tolist() == [0.3, 0.2, 0.9]

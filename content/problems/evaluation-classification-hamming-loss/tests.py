import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
hamming_loss, exact_match, jaccard = mod.hamming_loss, mod.exact_match, mod.jaccard


import numpy as np
import pytest

T, F = True, False


def test_two_rows_with_three_tags():
    Y, P = np.array([[T, F, T], [F, T, F]]), np.array([[T, F, F], [F, T, F]])
    assert hamming_loss(Y, P) == pytest.approx(1 / 6) and exact_match(Y, P) == 0.5
    assert jaccard(Y, P) == pytest.approx((1 / 2 + 1) / 2)
    assert all(type(f(Y, P)) is float for f in (hamming_loss, exact_match, jaccard))


def test_all_right_and_all_wrong():
    Y = np.array([[T, F], [F, T], [T, T]])
    assert (hamming_loss(Y, Y), exact_match(Y, Y), jaccard(Y, Y)) == (0, 1, 1)
    assert (hamming_loss(Y, ~Y), exact_match(Y, ~Y), jaccard(Y, ~Y)) == (1, 0, 0)


def test_random_tables_agree_with_sets():
    rng = np.random.default_rng(0)
    Y, P = rng.random((2, 40, 7)) < 0.4
    sets = [(set(np.flatnonzero(y)), set(np.flatnonzero(p))) for y, p in zip(Y, P)]
    assert hamming_loss(Y, P) == pytest.approx(sum(len(a ^ b) for a, b in sets) / 280)
    assert exact_match(Y, P) == pytest.approx(sum(a == b for a, b in sets) / 40)
    assert jaccard(Y, P) == pytest.approx(
        sum(len(a & b) / len(a | b) if a | b else 1 for a, b in sets) / 40
    )


def test_an_empty_row_that_is_right():
    Y = np.array([[F, F], [T, F]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert jaccard(Y, Y) == 1 and jaccard(Y, np.array([[F, T], [T, F]])) == 0.5


def test_silence_looks_good_to_one_of_them():
    Y = np.zeros((50, 200), dtype=bool)
    Y[:, 11] = True
    silent = np.zeros_like(Y)
    assert (
        hamming_loss(Y, silent) == pytest.approx(0.005)
        and exact_match(Y, silent) == jaccard(Y, silent) == 0
    )


def test_tags_that_nobody_needs_change_only_the_hamming_loss():
    rng = np.random.default_rng(1)
    Y, P = rng.random((2, 30, 5)) < 0.5
    more = np.zeros((30, 45), dtype=bool)
    Y2, P2 = np.hstack([Y, more]), np.hstack([P, more])
    assert hamming_loss(Y2, P2) == pytest.approx(hamming_loss(Y, P) / 10)
    assert jaccard(Y2, P2) == pytest.approx(jaccard(Y, P)) and exact_match(
        Y2, P2
    ) == exact_match(Y, P)


def test_the_mean_goes_over_the_rows():
    # One row with four of four tags, one with none of one.
    # Counted together it would be 4 of 6.
    Y, P = (
        np.array([[T, T, T, T], [T, F, F, F]]),
        np.array([[T, T, T, T], [F, T, F, F]]),
    )
    assert jaccard(Y, P) == 0.5


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(2)
    Y, P = rng.random((2, 60, 6)) < 0.5
    Y[:, 0] = True  # no empty rows
    assert hamming_loss(Y, P) == pytest.approx(metrics.hamming_loss(Y, P))
    assert exact_match(Y, P) == pytest.approx(metrics.accuracy_score(Y, P))
    assert jaccard(Y, P) == pytest.approx(
        metrics.jaccard_score(Y, P, average="samples")
    )

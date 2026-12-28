import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
improve, search = mod.improve, mod.search


def test_one_round_by_hand():
    seen = []

    def score(W):
        seen.append(W.copy())
        return W[:, 0]

    mean, std = improve(
        score,
        np.array([1.0, 2.0]),
        np.array([0.5, 3.0]),
        6,
        2,
        np.random.default_rng(1),
    )
    W = np.array([1.0, 2.0]) + np.array([0.5, 3.0]) * np.random.default_rng(1).normal(
        size=(6, 2)
    )
    assert len(seen) == 1 and seen[0] == pytest.approx(W)
    best = W[np.argsort(-W[:, 0])[:2]]
    assert mean == pytest.approx(best.mean(axis=0)) and std == pytest.approx(
        np.abs(best[0] - best[1]) / 2 + 0.02
    )


def test_equal_scores_keep_the_first():
    mean, _ = improve(
        lambda W: np.zeros(len(W)),
        np.zeros(3),
        np.ones(3),
        8,
        3,
        np.random.default_rng(2),
    )
    assert mean == pytest.approx(
        np.random.default_rng(2).normal(size=(8, 3))[:3].mean(axis=0)
    )


def test_what_is_passed_in_stays():
    mean, std = np.zeros(2), np.ones(2)
    improve(lambda W: W.sum(axis=1), mean, std, 5, 2, np.random.default_rng(3))
    assert mean.tolist() == [0, 0] and std.tolist() == [1, 1]


def test_the_top_of_a_hill_is_found():
    top = np.array([1.5, -0.7, 0.2])
    w = search(
        lambda W: -np.sum((W - top) ** 2, axis=1),
        3,
        25,
        40,
        8,
        np.random.default_rng(4),
    )
    assert w == pytest.approx(top, abs=0.05)


def test_a_score_with_jumps_is_no_problem():
    w = search(
        lambda W: np.floor(-10 * np.abs(W - 2).max(axis=1)),
        2,
        30,
        50,
        10,
        np.random.default_rng(5),
    )
    assert np.abs(w - 2).max() < 0.2


def test_no_rounds_mean_zeros():
    assert (
        search(lambda W: W[:, 0], 4, 0, 5, 2, np.random.default_rng(6)).tolist()
        == [0] * 4
    )


def test_the_pole_is_balanced():
    calls = []

    def score(W):
        calls.append(W.shape)
        return mod.balance(W, seed=len(calls))

    w = search(score, 4, 10, 20, 5, np.random.default_rng(7))
    assert (
        calls == [(20, 4)] * 10
        and np.mean([mod.balance(w[None], s)[0] for s in range(90, 100)]) > 450
    )

import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
softplus, jsd_estimate, infomax = mod.softplus, mod.jsd_estimate, mod.infomax


def test_softplus_works_for_every_number():
    with np.errstate(over="raise", invalid="raise"):
        got = softplus(np.array([[0.0, 5000.0], [-5000.0, 1.0]]))
    assert np.allclose(got, [[math.log(2), 5000], [0, math.log(1 + math.e)]])


def test_a_judge_who_never_decides():
    assert np.isclose(jsd_estimate(np.zeros(3), np.zeros(8)), -2 * math.log(2))


def test_a_certain_judge_is_right_or_very_wrong():
    assert jsd_estimate(np.full(4, 900.0), np.full(4, -900.0)) == 0
    assert np.isclose(jsd_estimate(np.full(4, -900.0), np.full(4, 900.0)), -1800)


def test_the_two_kinds_of_pairs_have_a_mean_each():
    same, other = np.array([math.log(3)]), np.array([[0.0, 0.0], [math.log(3), 0.0]])
    want = math.log(3 / 4) - (3 * math.log(2) + math.log(4)) / 4
    got = jsd_estimate(same, other)
    assert np.isclose(got, want) and isinstance(got, float)


def test_the_best_judge_measures_the_divergence():
    p = np.array([0.5, 0.3, 0.2, 0.0001])
    p = p / p.sum()
    q, middle = np.full(4, 0.25), None
    middle = (p + q) / 2
    jsd = (p * np.log(p / middle)).sum() / 2 + (q * np.log(q / middle)).sum() / 2
    T = np.log(p / q)
    rng = np.random.default_rng(0)
    draws = [T[rng.choice(4, size=200_000, p=d)] for d in (p, q)]
    assert abs(jsd_estimate(*draws) - (2 * jsd - 2 * math.log(2))) < 0.01
    assert jsd_estimate(*[d + 0.5 for d in draws]) < jsd_estimate(*draws)


def test_every_summary_meets_every_piece():
    rng = np.random.default_rng(1)
    pieces, summaries, W = (
        rng.normal(size=(4, 3, 5)),
        rng.normal(size=(4, 2)),
        rng.normal(size=(5, 2)),
    )
    same, other = [], []
    for i in range(4):
        for m in range(3):
            for j in range(4):
                (same if i == j else other).append(pieces[i, m] @ W @ summaries[j])
    assert len(same) == 12 and len(other) == 36
    assert np.isclose(
        infomax(pieces, summaries, W), jsd_estimate(np.array(same), np.array(other))
    )


def test_as_many_pieces_as_pictures_are_no_problem():
    # Codes with the product 0.75 with themselves and -0.25 with each other.
    codes = np.eye(4) - 1 / 4
    pieces = np.repeat(codes[:, None], 4, axis=1)
    assert infomax(pieces, codes, 100 * np.eye(4)) > -1e-9
    assert infomax(pieces.transpose(1, 0, 2), codes, 100 * np.eye(4)) < -10


def test_what_all_pieces_share_counts_more():
    rng = np.random.default_rng(3)
    shared, own = (
        np.sign(rng.normal(size=(50, 1, 10))),
        np.sign(rng.normal(size=(50, 5, 10))),
    )
    pieces, W = (
        np.concatenate([np.repeat(shared, 5, axis=1), own], axis=2),
        np.concatenate([np.eye(10)] * 2) / 2,
    )
    nothing, one, all_of_them = (
        infomax(pieces, g, W) for g in (np.zeros((50, 10)), own[:, 0], shared[:, 0])
    )
    assert one < nothing < all_of_them

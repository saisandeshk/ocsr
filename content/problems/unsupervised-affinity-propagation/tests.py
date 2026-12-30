import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
responsibilities, availabilities, affinity_propagation = (
    mod.responsibilities,
    mod.availabilities,
    mod.affinity_propagation,
)


import numpy as np


def similar(x, preference):
    X = np.asarray(x, dtype=float).reshape(len(x), -1)
    S = -((X[:, None] - X) ** 2).sum(axis=2)
    np.fill_diagonal(S, preference)
    return S


def test_the_first_letters_of_three_points():
    S = np.array([[-5.0, -1.0, -4.0], [-1.0, -5.0, -1.0], [-4.0, -1.0, -5.0]])
    got = responsibilities(S, np.zeros((3, 3)))
    assert got.tolist() == [[-4, 3, -3], [0, -4, 0], [-3, 3, -4]]


def test_support_comes_from_others():
    R = np.array([[-4.0, 3.0, -3.0], [0.5, -4.0, 2.0], [-3.0, 3.0, -1.0]])
    # Column 1: P is 3, -4, 3. Without 0: -1, without 2: -1, and for 1 itself 6.
    assert availabilities(R).tolist() == [[0.5, -1, 0], [-4, 6, -1], [-3.5, -1, 2]]


def test_both_letters_agree_with_loops():
    rng = np.random.default_rng(0)
    S, A = rng.normal(size=(2, 7, 7))
    R = responsibilities(S, A)
    for i, k in itertools.product(range(7), repeat=2):
        assert np.isclose(
            R[i, k], S[i, k] - max(A[i, j] + S[i, j] for j in range(7) if j != k)
        )
    got = availabilities(R)
    for i, k in itertools.product(range(7), repeat=2):
        gain = sum(max(0, R[j, k]) for j in range(7) if j not in (i, k)) + (
            R[k, k] if i != k else 0
        )
        assert np.isclose(got[i, k], gain if i == k else min(0, gain))


def test_three_heaps_elect_their_middle():
    x = [0.0, 1.0, 2.0, 10.0, 11.0, 12.5, 30.0, 31.0, 32.0]
    assert affinity_propagation(similar(x, -20.0)).tolist() == [
        1,
        1,
        1,
        4,
        4,
        4,
        7,
        7,
        7,
    ]


def test_whoever_wants_to_stands_for_themselves():
    x = np.random.default_rng(1).normal(size=6)
    assert affinity_propagation(similar(x, 10.0)).tolist() == list(range(6))


def test_for_clear_groups_the_election_finds_the_best_total():
    rng = np.random.default_rng(2)
    for _ in range(4):
        S = similar(
            rng.normal(size=(8, 2)) + np.repeat([[0, 0], [9, 0]], 4, axis=0), -12.0
        )
        got = affinity_propagation(S, damping=0.8, rounds=400)

        def worth(chosen):
            return sum(
                S[i, i] if i in chosen else max(S[i, k] for k in chosen)
                for i in range(8)
            )

        sets = [c for n in range(1, 9) for c in itertools.combinations(range(8), n)]
        assert np.isclose(worth(set(got.tolist())), max(worth(c) for c in sets))


def test_the_new_letters_are_mixed_with_the_old_ones():
    for preference in (-3.0, -8.0):
        S = similar([0.0, 1.0, 3.0, 9.0], preference)
        R = A = np.zeros((4, 4))
        for _ in range(3):
            R = 0.7 * R + 0.3 * responsibilities(S, A)
            A = 0.7 * A + 0.3 * availabilities(R)
        elected = np.flatnonzero(np.diag(A + R) > 0)
        got = affinity_propagation(S, damping=0.7, rounds=3)
        assert set(got.tolist()) == (set(elected.tolist()) or {-1})


def test_a_single_round_can_elect():
    # Everybody would rather stand for themselves: 0 is more than any similarity.
    S = similar([0.0, 1.0, 3.0], 0.0)
    assert affinity_propagation(S, rounds=1).tolist() == [0, 1, 2]


def test_without_rounds_nobody_is_elected():
    assert affinity_propagation(similar([0.0, 1.0, 2.0], -1.0), rounds=0).tolist() == [
        -1,
        -1,
        -1,
    ]


def test_the_tables_stay_as_they_are():
    S, A = similar([0.0, 1.0, 5.0], -2.0), np.ones((3, 3))
    copy = S.copy()
    R = responsibilities(S, A)
    before = R.copy()
    availabilities(R)
    affinity_propagation(S)
    assert np.array_equal(S, copy) and (A == 1).all() and np.array_equal(R, before)

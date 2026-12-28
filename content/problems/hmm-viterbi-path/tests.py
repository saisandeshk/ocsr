import itertools
import warnings

import numpy as np

from _load import load_solution

viterbi = load_solution(__file__).viterbi


import numpy as np
import pytest


def model(seed, K=3, M=4):
    rng = np.random.default_rng(seed)
    return (
        rng.dirichlet(np.ones(K)),
        rng.dirichlet(np.ones(K), size=K),
        rng.dirichlet(np.ones(M), size=K),
    )


def chance(s, pi, A, B, symbols):
    p = pi[s[0]] * B[s[0], symbols[0]]
    for t in range(1, len(symbols)):
        p *= A[s[t - 1], s[t]] * B[s[t], symbols[t]]
    return p


def test_a_single_symbol():
    pi, B = np.array([0.7, 0.3]), np.array([[0.1, 0.9], [0.8, 0.2]])
    path, score = viterbi(pi, np.eye(2), B, np.array([0]))
    assert (
        path.tolist() == [1]
        and score == pytest.approx(np.log(0.24))
        and type(score) is float
    )


def test_no_other_path_is_better():
    for seed in range(6):
        pi, A, B = model(seed)
        symbols = np.random.default_rng(seed).integers(0, 4, size=6)
        path, score = viterbi(pi, A, B, symbols)
        every = {
            s: chance(s, pi, A, B, symbols)
            for s in itertools.product(range(3), repeat=6)
        }
        assert path.shape == (6,) and path.dtype.kind == "i"
        assert tuple(path.tolist()) == max(
            every, key=every.get
        ) and score == pytest.approx(np.log(max(every.values())))


def test_the_end_changes_what_was_believed_before():
    # State 0 looks better in the first step.
    # But only state 1 leads to state 2, which alone shows the symbol 1.
    pi = np.array([0.9, 0.1, 0.0])
    A = np.array([[1.0, 0.0, 0.0], [0.0, 0.5, 0.5], [0.0, 0.0, 1.0]])
    B = np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    assert viterbi(pi, A, B, np.array([0, 0]))[0].tolist() == [0, 0]
    assert viterbi(pi, A, B, np.array([0, 0, 1]))[0].tolist() == [1, 1, 2]


def test_impossible_steps_give_no_warning():
    pi, A, B = (
        np.array([1.0, 0.0]),
        np.array([[0.0, 1.0], [1.0, 0.0]]),
        np.array([[1.0, 0.0], [0.5, 0.5]]),
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        path, score = viterbi(pi, A, B, np.array([0, 1, 0]))
    assert path.tolist() == [0, 1, 0] and score == pytest.approx(np.log(0.5))


def test_equal_paths_give_the_smallest_states():
    path, score = viterbi(
        np.full(3, 1 / 3),
        np.full((3, 3), 1 / 3),
        np.full((3, 2), 0.5),
        np.array([0, 1, 0, 0]),
    )
    assert path.tolist() == [0, 0, 0, 0] and score == pytest.approx(-4 * np.log(6))


def test_one_six_is_an_accident_and_many_are_not():
    pi, A = np.array([0.95, 0.05]), np.array([[0.95, 0.05], [0.1, 0.9]])
    B = np.array([[1 / 6] * 6, [0.1] * 5 + [0.5]])
    assert viterbi(pi, A, B, np.array([0, 1, 5, 2, 0, 3]))[0].tolist() == [0] * 6
    assert (
        viterbi(pi, A, B, np.array([0, 1, 3] + [5] * 8 + [0, 2, 1, 4, 3, 0]))[
            0
        ].tolist()
        == [0] * 3 + [1] * 8 + [0] * 6
    )


def test_ten_thousand_steps_are_no_problem():
    pi, A, B = (
        np.array([0.5, 0.5]),
        np.array([[0.9, 0.1], [0.1, 0.9]]),
        np.array([[0.9, 0.1], [0.1, 0.9]]),
    )
    symbols = np.repeat([0, 1, 0, 1], 2500)
    path, score = viterbi(pi, A, B, symbols)
    assert np.array_equal(path, symbols)
    assert score == pytest.approx(
        np.log(0.5) + 10_000 * np.log(0.9) + 9996 * np.log(0.9) + 3 * np.log(0.1)
    )


def test_the_score_is_the_probability_of_the_path():
    pi, A, B = model(9, K=4, M=5)
    symbols = np.random.default_rng(9).integers(0, 5, size=40)
    path, score = viterbi(pi, A, B, symbols)
    assert score == pytest.approx(np.log(chance(path, pi, A, B, symbols)))


def test_the_tables_stay_as_they_are():
    pi, A, B = model(7)
    copies = pi.copy(), A.copy(), B.copy()
    viterbi(pi, A, B, np.array([0, 1, 2]))
    assert all(np.array_equal(a, b) for a, b in zip((pi, A, B), copies))

import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
backward, posteriors = mod.backward, mod.posteriors


import numpy as np


def model(seed, K=3, M=4):
    rng = np.random.default_rng(seed)
    return (
        rng.dirichlet(np.ones(K)),
        rng.dirichlet(np.ones(K), size=K),
        rng.dirichlet(np.ones(M), size=K),
    )


def by_all_paths(pi, A, B, symbols):
    K, T = len(pi), len(symbols)
    total = np.zeros((T, K))
    for s in itertools.product(range(K), repeat=T):
        p = pi[s[0]] * B[s[0], symbols[0]]
        for t in range(1, T):
            p *= A[s[t - 1], s[t]] * B[s[t], symbols[t]]
        total[np.arange(T), list(s)] += p
    return total / total.sum(axis=1, keepdims=True)


def test_the_last_step_has_nothing_to_explain():
    _, A, B = model(0)
    assert np.allclose(backward(A, B, np.array([2])), [[1 / 3] * 3])
    assert np.allclose(backward(A, B, np.array([0, 1, 2]))[-1], 1 / 3)


def test_one_step_back_by_hand():
    A, B = np.array([[0.5, 0.5], [0.0, 1.0]]), np.array([[0.9, 0.1], [0.2, 0.8]])
    # From 0: 0.5 * 0.1 + 0.5 * 0.8 = 0.45. From 1: 0.8.
    assert np.allclose(backward(A, B, np.array([0, 1]))[0], [0.45 / 1.25, 0.8 / 1.25])


def test_backward_is_the_probability_of_the_future():
    _, A, B = model(1)
    symbols = np.array([1, 0, 3, 2, 2])
    for t in range(4):
        future = [by_future(k, A, B, symbols[t + 1 :]) for k in range(3)]
        assert np.allclose(backward(A, B, symbols)[t], np.array(future) / sum(future))


def by_future(state, A, B, symbols):
    if not len(symbols):
        return 1.0
    return sum(
        A[state, j] * B[j, symbols[0]] * by_future(j, A, B, symbols[1:])
        for j in range(len(A))
    )


def test_the_posteriors_agree_with_all_paths():
    for seed in range(5):
        pi, A, B = model(seed)
        symbols = np.random.default_rng(seed).integers(0, 4, size=6)
        got = posteriors(pi, A, B, symbols)
        assert got.shape == (6, 3) and np.allclose(got, by_all_paths(pi, A, B, symbols))


def test_a_later_symbol_changes_the_past():
    # Only state 1 can ever show the symbol 1, and nobody changes the state.
    pi, B = np.array([0.9, 0.1]), np.array([[1.0, 0.0], [0.5, 0.5]])
    assert posteriors(pi, np.eye(2), B, np.array([0, 0]))[0, 1] < 0.05
    assert np.allclose(posteriors(pi, np.eye(2), B, np.array([0, 0, 1])), [[0, 1]] * 3)


def test_the_best_states_need_not_make_a_path():
    pi, A = np.array([0.4, 0.3, 0.3]), np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 0, 1.0]])
    got = posteriors(pi, A, np.ones((3, 1)), np.array([0, 0]))
    assert np.allclose(got, [[0.4, 0.3, 0.3], [0.4, 0, 0.6]])
    assert A[got[0].argmax(), got[1].argmax()] == 0


def test_ten_thousand_steps_do_not_end_in_nan():
    pi, A, B = model(2)
    symbols = np.random.default_rng(3).integers(0, 4, size=10_000)
    got = posteriors(pi, A, B, symbols)
    assert np.isfinite(got).all() and np.allclose(got.sum(axis=1), 1)
    # The middle does not depend on what is 200 steps away.
    assert np.allclose(
        got[5000], posteriors(np.full(3, 1 / 3), A, B, symbols[4800:5200])[200]
    )


def test_the_tables_stay_as_they_are():
    pi, A, B = model(4)
    copies = pi.copy(), A.copy(), B.copy()
    posteriors(pi, A, B, np.array([0, 1, 2]))
    assert all(np.array_equal(a, b) for a, b in zip((pi, A, B), copies))

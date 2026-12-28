import itertools

import numpy as np

from _load import load_solution

forward = load_solution(__file__).forward


import numpy as np
import pytest


def model(seed, K=3, M=4):
    rng = np.random.default_rng(seed)
    return (
        rng.dirichlet(np.ones(K)),
        rng.dirichlet(np.ones(K), size=K),
        rng.dirichlet(np.ones(M), size=K),
    )


def paths(pi, A, B, symbols):
    """Each sequence of states with its probability together with the symbols."""
    for s in itertools.product(range(len(pi)), repeat=len(symbols)):
        p = pi[s[0]] * B[s[0], symbols[0]]
        for t in range(1, len(symbols)):
            p *= A[s[t - 1], s[t]] * B[s[t], symbols[t]]
        yield s, p


def test_a_single_symbol():
    pi, A, B = np.array([0.25, 0.75]), np.eye(2), np.array([[0.8, 0.2], [0.4, 0.6]])
    states, total = forward(pi, A, B, np.array([0]))
    assert (
        np.allclose(states, [[0.4, 0.6]])
        and total == pytest.approx(np.log(0.5))
        and type(total) is float
    )


def test_the_first_state_does_not_change_before_the_first_symbol():
    # The states always swap. The first symbol shows state 0,
    # so step 2 is surely state 1.
    pi, A, B = (
        np.array([0.5, 0.5]),
        np.array([[0.0, 1.0], [1.0, 0.0]]),
        np.array([[1.0, 0.0], [0.5, 0.5]]),
    )
    states, total = forward(pi, A, B, np.array([1, 0]))
    assert np.allclose(states, [[0, 1], [1, 0]]) and total == pytest.approx(
        np.log(0.25)
    )


def test_the_likelihood_is_the_sum_over_all_paths():
    for seed in range(4):
        pi, A, B = model(seed)
        symbols = np.random.default_rng(seed).integers(0, 4, size=5)
        assert forward(pi, A, B, symbols)[1] == pytest.approx(
            np.log(sum(p for _, p in paths(pi, A, B, symbols)))
        )


def test_each_row_knows_the_symbols_up_to_its_step():
    pi, A, B = model(5)
    symbols = np.array([3, 0, 1, 2])
    states, _ = forward(pi, A, B, symbols)
    assert states.shape == (4, 3)
    for t in range(4):
        ends = np.zeros(3)
        for s, p in paths(pi, A, B, symbols[: t + 1]):
            ends[s[-1]] += p
        assert np.allclose(states[t], ends / ends.sum())


def test_the_table_goes_from_the_row_to_the_column():
    # From state 0 one always goes to 1, and there one stays.
    pi, A, B = (
        np.array([1.0, 0.0]),
        np.array([[0.0, 1.0], [0.0, 1.0]]),
        np.full((2, 2), 0.5),
    )
    assert np.allclose(
        forward(pi, A, B, np.array([0, 0, 1]))[0], [[1, 0], [0, 1], [0, 1]]
    )


def test_all_sequences_of_three_add_up_to_one():
    pi, A, B = model(6, K=2, M=3)
    total = sum(
        np.exp(forward(pi, A, B, np.array(s))[1])
        for s in itertools.product(range(3), repeat=3)
    )
    assert total == pytest.approx(1)


def test_ten_thousand_steps_do_not_end_in_zero():
    pi, A = np.array([0.5, 0.5]), np.array([[0.9, 0.1], [0.1, 0.9]])
    states, total = forward(pi, A, np.full((2, 6), 1 / 6), np.zeros(10_000, dtype=int))
    assert total == pytest.approx(-10_000 * np.log(6)) and np.allclose(states, 0.5)


def test_a_run_of_sixes_raises_the_suspicion():
    pi, A = np.array([0.9, 0.1]), np.array([[0.95, 0.05], [0.1, 0.9]])
    B = np.array([[1 / 6] * 6, [0.1] * 5 + [0.5]])
    loaded = forward(pi, A, B, np.array([0, 5, 5, 5, 5, 1, 2, 3, 0]))[0][:, 1]
    assert (np.diff(loaded[:5]) > 0).all() and loaded[4] > 0.7 > 0.4 > loaded[-1]


def test_the_tables_stay_as_they_are():
    pi, A, B = model(7)
    copies = pi.copy(), A.copy(), B.copy()
    forward(pi, A, B, np.array([0, 1, 2]))
    assert all(np.array_equal(a, b) for a, b in zip((pi, A, B), copies))

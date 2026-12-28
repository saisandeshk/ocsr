import itertools
import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
point, pointer_sequence, sequence_loss = (
    _module.point,
    _module.pointer_sequence,
    _module.sequence_loss,
)

SORT = np.array([[50.0, 1.0]]), np.array([[-50.0, 0.0]]), np.array([10.0, -20.0])
START = np.array([-1.0])


def some(n=5, d=3, a=4, seed=0):
    rng = np.random.default_rng(seed)
    weights = rng.normal(size=(d, a)), rng.normal(size=(d, a)), 2 * rng.normal(size=a)
    return rng.normal(size=d), rng.normal(size=(n, d)), weights


def by_hand(q, E, weights, used):
    W_e, W_q, v = weights
    exps = []
    for j, row in enumerate(E):
        s = sum(
            v[k] * math.tanh(row @ W_e[:, k] + q @ W_q[:, k]) for k in range(len(v))
        )
        exps.append(0.0 if used[j] else math.exp(s))
    return np.array(exps) / sum(exps)


def test_the_probabilities_agree_with_loops():
    q, E, weights = some()
    for used in ([False] * 5, [True, False, False, True, False]):
        got = point(q, E, weights, np.array(used))
        assert got.shape == (5,) and np.allclose(got, by_hand(q, E, weights, used))


def test_what_is_used_has_no_probability_and_the_rest_adds_up():
    q, E, weights = some(seed=1)
    got = point(q, E, weights, np.array([False, True, True, False, True]))
    assert (got[[1, 2, 4]] == 0).all() and np.isclose(got.sum(), 1)
    assert np.allclose(
        point(q, E, weights, np.array([True, True, False, True, True])), [0, 0, 1, 0, 0]
    )


def test_the_same_weights_sort_any_number_of_numbers():
    rng = np.random.default_rng(2)
    for n in (1, 2, 6, 20):
        x = rng.permutation(20)[:n] / 20
        got = pointer_sequence(START, x[:, None], SORT)
        assert got == np.argsort(x).tolist() and all(type(j) is int for j in got)


def test_the_last_input_is_the_next_state():
    # The score is largest for the input closest behind the state,
    # so the way depends on where one stands.
    q, E, weights = some(n=6, seed=3)
    used, want = [False] * 6, []
    for _ in range(6):
        j = int(np.argmax(by_hand(q, E, weights, used)))
        want.append(j)
        used[j], q = True, E[j]
    assert pointer_sequence(some(n=6, seed=3)[0], E, weights) == want


def test_equal_inputs_are_taken_from_the_left():
    weights = np.ones((2, 1)), np.zeros((2, 1)), np.ones(1)
    assert pointer_sequence(np.zeros(2), np.ones((4, 2)), weights) == [0, 1, 2, 3]


def test_the_probabilities_of_all_orders_add_up_to_one():
    q, E, weights = some(n=4, seed=4)
    total = sum(
        math.exp(-sequence_loss(q, E, weights, list(o)))
        for o in itertools.permutations(range(4))
    )
    assert np.isclose(total, 1)


def test_the_loss_of_a_beginning_by_hand():
    q, E, weights = some(seed=5)
    first = by_hand(q, E, weights, [False] * 5)[3]
    second = by_hand(E[3], E, weights, [False, False, False, True, False])[0]
    got = sequence_loss(q, E, weights, [3, 0])
    assert np.isclose(got, -math.log(first) - math.log(second)) and type(got) is float
    assert sequence_loss(q, E, weights, []) == 0


def test_an_absurd_order_has_a_finite_loss():
    weights = np.array([[1.0]]), np.array([[0.0]]), np.array([2000.0])
    E = np.array([[5.0], [-5.0]])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.isclose(sequence_loss(START, E, weights, [1, 0]), 4000 * math.tanh(5))


def test_what_is_passed_in_stays():
    q, E, weights = some(seed=6)
    used, before = np.array([False, True, False, False, False]), (q.copy(), E.copy())
    point(q, E, weights, used)
    pointer_sequence(q, E, weights)
    sequence_loss(q, E, weights, [1, 0])
    assert np.array_equal(q, before[0]) and np.array_equal(E, before[1])
    assert used.tolist() == [False, True, False, False, False]

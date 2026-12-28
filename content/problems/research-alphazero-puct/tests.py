import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
puct, search, policy, moves, play = (
    mod.puct,
    mod.search,
    mod.policy,
    mod.moves,
    mod.play,
)


def blind(state):
    n = len(moves(state))
    return np.full(n, 1 / n), 0.0


def best(state, simulations, net=blind):
    return moves(state)[search(state, net, simulations, 1.5).argmax()]


def test_the_score_by_hand():
    W, N, P = (
        np.array([3.0, 0.0, -1.0]),
        np.array([4.0, 0.0, 4.0]),
        np.array([0.5, 0.3, 0.2]),
    )
    # The square root of 1 + 8 is 3.
    assert puct(W, N, P, 2.0) == pytest.approx(
        [0.75 + 2 * 0.5 * 3 / 5, 2 * 0.3 * 3, -0.25 + 2 * 0.2 * 3 / 5]
    )


def test_before_any_visit_the_network_decides():
    assert puct(np.zeros(3), np.zeros(3), np.array([0.2, 0.7, 0.1]), 1.0).argmax() == 1


def test_every_simulation_is_a_visit_of_the_root():
    for n in (1, 7, 100):
        N = search((2, 3), blind, n, 1.0)
        assert N.sum() == n and N.shape == (5,)


def test_taking_the_last_stone_wins():
    assert best((4,), 100) == (0, 4) and best((0, 2), 100) == (1, 2)


def test_a_result_changes_its_sign_on_the_way_up():
    # Two equal heaps are lost for whoever moves. So one makes them equal.
    assert best((1, 3), 400) == (1, 2) and best((2, 5), 1500) == (1, 3)


def test_the_winning_move_among_three_heaps():
    assert best((1, 2, 4), 1500) == (2, 1)


def test_the_network_is_asked_once_for_each_position():
    asked = []

    def net(state):
        asked.append(state)
        return blind(state)

    search((2, 2, 1), net, 300, 1.5)
    assert (
        len(asked) == len(set(asked))
        and asked[0] == (2, 2, 1)
        and (0, 0, 0) not in asked
    )


def test_a_good_network_needs_fewer_simulations():
    def clever(state):
        P, _ = blind(state)
        return P, 1.0 if np.bitwise_xor.reduce(state) else -1.0

    assert best((3, 4, 5), 40, clever) == (0, 2)


def test_probabilities_from_visits():
    N = np.array([10.0, 30.0, 60.0, 0.0])
    assert policy(N, 1.0) == pytest.approx([0.1, 0.3, 0.6, 0]) and policy(
        N, 0.5
    ) == pytest.approx(np.array([1, 9, 36, 0]) / 46)
    assert policy(N, 0.001) == pytest.approx([0, 0, 1, 0]) and policy(
        np.array([5, 5]), 0.001
    ) == pytest.approx([0.5, 0.5])

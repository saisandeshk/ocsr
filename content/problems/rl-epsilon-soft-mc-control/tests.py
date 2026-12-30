import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
play, improve, learn = mod.play, mod.improve, mod.learn


def corridor(s, a, rng):
    """From 0 to 3 with action 2, which pays 5 at the end.

    Actions 0 and 1 stay in place and cost 1.
    """
    t = s + (a == 2)
    return t, 5.0 if t == 3 else -1.0, t == 3


def dice(total, action, rng):
    if action == 0:
        return total, float(total), True
    total += int(rng.integers(1, 7))
    return (0, 0.0, True) if total > 12 else (total, 0.0, False)


def exact(eps):
    """What rolling is worth at each sum, for a player who errs
    with the probability eps."""
    value, going = np.zeros(13), np.zeros(13)
    for s in range(12, -1, -1):
        going[s] = sum(value[s + d] for d in range(1, 7) if s + d <= 12) / 6
        value[s] = (1 - eps) * max(s, going[s]) + eps * (s + going[s]) / 2
    return going, value


def test_a_game_goes_from_state_0_to_the_end():
    Q = np.zeros((4, 3))
    Q[:, 2] = 1.0
    game = play(corridor, Q, 0.0, np.random.default_rng(0))
    assert game == [(0, 2, -1.0), (1, 2, -1.0), (2, 2, 5.0)]


def test_a_game_holds_the_random_moves_too():
    Q = np.zeros((4, 3))
    Q[:, 2] = 1.0
    games, rng = [], np.random.default_rng(1)
    for _ in range(30):
        games.append(play(corridor, Q, 0.9, rng))
        assert [a for _, a, _ in games[-1]].count(2) == 3 and games[-1][-1] == (
            2,
            2,
            5.0,
        )
    assert {a for game in games for _, a, _ in game} == {0, 1, 2}
    np.testing.assert_array_equal(Q, [[0, 0, 1]] * 4)


def test_each_move_gets_what_came_after_it():
    Q, N = np.zeros((3, 2)), np.zeros((3, 2))
    assert improve(Q, N, [(0, 1, 1.0), (2, 0, 2.0), (1, 1, 4.0)], 0.5) is None
    np.testing.assert_allclose(Q, [[0, 3], [0, 4], [4, 0]])
    np.testing.assert_array_equal(N, [[0, 1], [0, 1], [1, 0]])


def test_the_table_is_the_mean_of_all_games():
    Q, N = np.zeros((1, 2)), np.zeros((1, 2))
    for result in (4.0, 8.0, 3.0):
        improve(Q, N, [(0, 0, result)], 1.0)
    assert Q[0, 0] == pytest.approx(5.0) and N[0, 0] == 3 and Q[0, 1] == 0


def test_the_same_move_twice_in_a_game_counts_twice():
    Q, N = np.zeros((1, 1)), np.zeros((1, 1))
    improve(Q, N, [(0, 0, 1.0), (0, 0, 1.0), (0, 0, 1.0)], 1.0)
    assert Q[0, 0] == pytest.approx(2.0) and N[0, 0] == 3


def test_without_exploring_it_stops_at_once_forever():
    Q = learn(dice, 13, 2, 200, 0.0, 1.0, np.random.default_rng(0))
    np.testing.assert_array_equal(Q, np.zeros((13, 2)))


def test_it_plays_as_many_games_as_it_is_told():
    pays = iter(range(1, 100))
    # Each game is one move, and pays 1, 2, 3 and so on. The mean of 1 to 7 is 4.
    Q = learn(
        lambda s, a, rng: (0, float(next(pays)), True),
        *(1, 1, 7, 0.5, 1.0, np.random.default_rng(0)),
    )
    assert Q[0, 0] == pytest.approx(4)


def test_it_finds_out_when_to_stop():
    Q = learn(dice, 13, 2, 12_000, 0.2, 1.0, np.random.default_rng(3))
    assert (
        Q[:7].argmax(axis=1).tolist() == [1] * 7
        and Q[8:].argmax(axis=1).tolist() == [0] * 5
    )
    # Stopping has no chance in it.
    np.testing.assert_allclose(Q[8:, 0], np.arange(8, 13))


def test_the_values_are_those_of_a_player_who_errs():
    Q = learn(dice, 13, 2, 12_000, 0.2, 1.0, np.random.default_rng(4))
    going, _ = exact(0.2)
    assert Q[0, 1] == pytest.approx(going[0], abs=0.25)
    assert going[0] < exact(0.0)[0][0] - 1


def test_the_same_seed_gives_the_same_table():
    one, two = (
        learn(dice, 13, 2, 300, 0.3, 0.9, np.random.default_rng(7)) for _ in range(2)
    )
    np.testing.assert_array_equal(one, two)

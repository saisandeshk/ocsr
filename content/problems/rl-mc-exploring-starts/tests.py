import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
finish, learn = mod.finish, mod.learn


def table(n):
    return np.array(
        [[0.0 if 1 <= a <= s else -np.inf for a in range(4)] for s in range(n + 1)]
    )


def simulate(n, games, rng):
    """The same by hand, with a list of all results for each move."""
    seen = {}

    def best(s):
        return max(
            range(1, min(3, s) + 1), key=lambda a: np.mean(seen.get((s, a), [0.0]))
        )

    for _ in range(games):
        s = int(rng.integers(1, n + 1))
        a = int(rng.integers(1, min(3, s) + 1))
        moves = []
        while True:
            moves.append((s, a))
            s -= a
            if not s:
                break
            a = best(s)
        for i, move in enumerate(reversed(moves)):
            seen.setdefault(move, []).append(-1.0 if i % 2 == 0 else 1.0)
    return seen


def test_a_game_of_one_match_is_over_at_once():
    assert finish(table(3), 1, 1) == [(1, 1)] and finish(table(3), 3, 3) == [(3, 3)]


def test_a_game_follows_the_table_after_the_first_move():
    Q = table(7)
    Q[4, 3], Q[2, 2] = 0.5, 0.25
    assert finish(Q, 7, 3) == [(7, 3), (4, 3), (1, 1)]
    assert finish(Q, 5, 3) == [(5, 3), (2, 2)]


def test_equal_moves_go_to_the_smallest_and_the_table_stays():
    Q = table(5)
    assert finish(Q, 5, 2) == [(5, 2), (3, 1), (2, 1), (1, 1)]
    np.testing.assert_array_equal(Q, table(5))


def test_a_single_match_is_always_lost():
    Q = learn(1, 5, np.random.default_rng(0))
    assert (
        Q.shape == (2, 4)
        and Q[1, 1] == -1.0
        and np.isinf(np.delete(Q.ravel(), 5)).all()
    )


def test_the_table_holds_the_mean_of_every_move_of_every_game():
    for seed in range(5):
        got = learn(9, 60, np.random.default_rng(seed))
        seen = simulate(9, 60, np.random.default_rng(seed))
        want = table(9)
        for move, results in seen.items():
            want[move] = np.mean(results)
        np.testing.assert_allclose(got, want, atol=1e-12)


def test_moves_that_are_not_allowed_are_never_made():
    Q = learn(6, 300, np.random.default_rng(1))
    np.testing.assert_array_equal(np.isinf(Q), np.isinf(table(6)))


def test_it_finds_the_trick_with_the_fours():
    Q = learn(15, 4000, np.random.default_rng(2))
    for s in range(2, 16):
        if (s - 1) % 4:
            assert Q[s].argmax() == (s - 1) % 4, f"{s} matches"
            assert Q[s].max() > 0.7
        else:
            assert Q[s].max() < -0.7


def test_the_seed_decides_everything():
    one, two, other = (
        learn(10, 200, np.random.default_rng(seed)) for seed in (5, 5, 6)
    )
    np.testing.assert_array_equal(one, two)
    assert not np.array_equal(one, other)

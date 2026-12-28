import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
update, sarsa = mod.update, mod.sarsa


def pick(Q, s, eps, rng):
    if rng.random() < eps:
        return int(rng.integers(Q.shape[1]))
    return int(Q[s].argmax())


def cliff(s, a, rng):
    y, x = divmod(s, 8)
    dy, dx = ((-1, 0), (0, 1), (1, 0), (0, -1))[a]
    y, x = min(3, max(0, y + dy)), min(7, max(0, x + dx))
    if y == 3 and 0 < x < 7:
        return 24, -100.0, False
    return y * 8 + x, -1.0, (y, x) == (3, 7)


def test_a_step_learns_from_the_action_that_follows():
    Q = np.array([[1.0, 0.0], [4.0, 6.0]])
    # The next action is the worse one: 2 + 0.5 * 4 = 4,
    # and a quarter of the way from 1 is 1.75.
    assert update(Q, 0, 0, 2.0, 1, 0, False, lr=0.25, gamma=0.5) is None
    np.testing.assert_allclose(Q, [[1.75, 0], [4, 6]])


def test_after_the_last_step_nothing_follows():
    Q = np.array([[0.0, 2.0], [50.0, 50.0]])
    update(Q, 0, 1, 3.0, 1, 0, True, lr=0.5, gamma=0.9)
    np.testing.assert_allclose(Q, [[0, 2.5], [50, 50]])


def test_the_player_takes_the_action_that_it_learned_from():
    steps = []

    def play(s, a, rng):
        steps.append((s, a))
        return (s + 1) % 3, float(a), len(steps) % 7 == 0

    Q = sarsa(play, 0, 3, 2, 12, 0.5, 0.9, 0.5, np.random.default_rng(3))
    want, rng, seen = np.zeros((3, 2)), np.random.default_rng(3), []
    for _ in range(12):
        s, a = 0, pick(want, 0, 0.5, rng)
        for i in range(7):
            seen.append((s, a))
            t = (s + 1) % 3
            b = pick(want, t, 0.5, rng) if i < 6 else 0
            want[s, a] += 0.5 * (a + (0.9 * want[t, b] if i < 6 else 0) - want[s, a])
            s, a = t, b
    assert steps == seen
    np.testing.assert_allclose(Q, want)


def test_no_games_leave_the_table_at_zero():
    np.testing.assert_array_equal(
        sarsa(cliff, 24, 32, 4, 0, 0.1, 1.0, 0.1, np.random.default_rng(0)),
        np.zeros((32, 4)),
    )


def test_it_learns_the_worth_of_a_player_who_errs():
    # From state 0, action 1 pays 1 and leads to 1.
    # There, action 0 pays 4 and action 1 nothing.
    def play(s, a, rng):
        return (
            (0, 0.0, True)
            if (s, a) == (0, 0)
            else (1, 1.0, False)
            if s == 0
            else (1, 4.0 * (a == 0), True)
        )

    Q = sarsa(play, 0, 2, 2, 20_000, 0.01, 1.0, 0.5, np.random.default_rng(0))
    # In state 1 it errs in a quarter of all cases, so it is worth 3 there, and not 4.
    assert Q[0, 1] == pytest.approx(4.0, abs=0.25) and Q[1, 0] == pytest.approx(
        4.0, abs=0.01
    )


def test_it_keeps_away_from_the_edge():
    for seed in (0, 1, 2):
        Q = sarsa(cliff, 24, 32, 4, 1000, 0.1, 1.0, 0.1, np.random.default_rng(seed))
        s, done, way = 24, False, []
        while not done and len(way) < 40:
            s, _, done = cliff(s, int(Q[s].argmax()), None)
            way.append(s)
        assert done and not {17, 18, 19, 20, 21} & set(way), (
            "the way runs along the edge"
        )

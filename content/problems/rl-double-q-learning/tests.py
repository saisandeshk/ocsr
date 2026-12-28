import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
update, double_q = mod.update, mod.double_q


def pick(Q, s, eps, rng):
    if rng.random() < eps:
        return int(rng.integers(Q.shape[1]))
    return int(Q[s].argmax())


def hall(s, a, rng):
    return (1, 0.0, a == 0) if s == 0 else (1, rng.normal(-0.1, 1.0), True)


def test_one_table_picks_and_the_other_one_says_the_worth():
    chooser = np.array([[0.0, 1.0, 0.0], [2.0, 9.0, 3.0]])
    judge = np.array([[7.0, 7.0, 7.0], [8.0, 4.0, 6.0]])
    # The chooser likes action 1, and the judge gives 4 for it: 1 + 0.5 * 4 = 3,
    # half of the way from 1.
    assert update(chooser, judge, 0, 1, 1.0, 1, False, lr=0.5, gamma=0.5) is None
    np.testing.assert_allclose(chooser, [[0, 2, 0], [2, 9, 3]])
    np.testing.assert_array_equal(judge, [[7, 7, 7], [8, 4, 6]])


def test_after_the_last_step_nobody_is_asked():
    chooser, judge = np.zeros((2, 2)), np.full((2, 2), 50.0)
    update(chooser, judge, 0, 0, 2.0, 1, True, lr=0.25, gamma=1.0)
    np.testing.assert_allclose(chooser, [[0.5, 0], [0, 0]])


def test_the_first_of_equal_actions_counts():
    chooser, judge = np.array([[0.0, 0.0, 0.0]]), np.array([[1.0, 2.0, 3.0]])
    update(chooser, judge, 0, 2, 0.0, 0, False, lr=1.0, gamma=1.0)
    np.testing.assert_allclose(chooser, [[0, 0, 1]])


def test_one_long_run_step_by_step():
    def play(s, a, rng):
        return (s + a + 1) % 3, float(rng.normal()), bool(rng.random() < 0.25)

    got = double_q(play, 1, 3, 4, 60, 0.4, 0.8, 0.3, np.random.default_rng(2))
    tables, rng = [np.zeros((3, 4)), np.zeros((3, 4))], np.random.default_rng(2)
    for _ in range(60):
        s, done = 1, False
        while not done:
            a = pick(tables[0] + tables[1], s, 0.3, rng)
            t, r, done = play(s, a, rng)
            i = 0 if rng.random() < 0.5 else 1
            mine, other = tables[i], tables[1 - i]
            best = max(range(4), key=lambda b: mine[t, b])
            mine[s, a] += 0.4 * (r + (0 if done else 0.8 * other[t, best]) - mine[s, a])
            s = t
    np.testing.assert_allclose(got, (tables[0] + tables[1]) / 2)


def test_it_does_not_think_too_well_of_the_hall():
    hope = [
        double_q(hall, 0, 2, 10, 150, 0.1, 1.0, 0.1, np.random.default_rng(i))[
            0, 1:
        ].mean()
        for i in range(120)
    ]
    assert np.mean(hope) < 0.02


def test_most_players_go_home():
    tables = [
        double_q(hall, 0, 2, 10, 300, 0.1, 1.0, 0.1, np.random.default_rng(i))
        for i in range(80)
    ]
    assert np.mean([Q[0].argmax() == 0 for Q in tables]) > 0.8


def test_a_world_without_chance_is_learned_exactly():
    def play(s, a, rng):
        t = s + (1 if a else -1)
        return t, {0: 1.0, 3: 10.0}.get(t, 0.0), t in (0, 3)

    Q = double_q(play, 1, 4, 2, 3000, 0.2, 0.5, 0.3, np.random.default_rng(0))
    assert Q[1] == pytest.approx([1, 5], abs=0.01) and Q[2, 1] == pytest.approx(
        10, abs=0.01
    )

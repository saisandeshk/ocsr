import numpy as np

from _load import load_solution

mod = load_solution(__file__)
dyna_q = mod.dyna_q


def pick(Q, s, eps, rng):
    if rng.random() < eps:
        return int(rng.integers(Q.shape[1]))
    return int(rng.choice(np.flatnonzero(Q[s] == Q[s].max())))


def line(s, a):
    t = max(0, s + (1 if a else -1))
    return t, float(t == 5), t == 5


def test_a_world_with_one_step():
    Q, steps = dyna_q(
        lambda s, a: (0, 2.0, True),
        0,
        1,
        1,
        3,
        0,
        0.5,
        0.9,
        0.1,
        np.random.default_rng(0),
    )
    # 1, 1.5, 1.75: halfway to 2 with each game.
    np.testing.assert_allclose(Q, [[1.75]])
    assert list(steps) == [1, 1, 1]


def test_planning_learns_more_from_the_same_step():
    Q, _ = dyna_q(
        lambda s, a: (0, 2.0, True),
        0,
        1,
        1,
        1,
        3,
        0.5,
        0.9,
        0.1,
        np.random.default_rng(0),
    )
    # One real step and three in the head: 1, 1.5, 1.75, 1.875.
    np.testing.assert_allclose(Q, [[1.875]])


def test_without_planning_it_is_q_learning():
    Q, steps = dyna_q(line, 0, 6, 2, 8, 0, 0.3, 0.9, 0.2, np.random.default_rng(1))
    want, rng, count = np.zeros((6, 2)), np.random.default_rng(1), []
    for _ in range(8):
        s, done, n = 0, False, 0
        while not done:
            a = pick(want, s, 0.2, rng)
            t, r, done = line(s, a)
            want[s, a] += 0.3 * (r + (0 if done else 0.9 * want[t].max()) - want[s, a])
            s, n = t, n + 1
        count.append(n)
    np.testing.assert_allclose(Q, want)
    assert list(steps) == count


def test_the_draws_follow_the_order_of_the_first_tries():
    Q, steps = dyna_q(line, 0, 6, 2, 5, 4, 0.3, 0.9, 0.2, np.random.default_rng(2))
    want, rng, known, count = np.zeros((6, 2)), np.random.default_rng(2), {}, []
    for _ in range(5):
        s, done, n = 0, False, 0
        while not done:
            a = pick(want, s, 0.2, rng)
            t, r, done = line(s, a)
            known[s, a] = (t, r, done)
            todo = [(s, a)] + [list(known)[rng.integers(len(known))] for _ in range(4)]
            for u, b in todo:
                v, q, end = known[u, b]
                want[u, b] += 0.3 * (
                    q + (0 if end else 0.9 * want[v].max()) - want[u, b]
                )
            s, n = t, n + 1
        count.append(n)
    np.testing.assert_allclose(Q, want)
    assert list(steps) == count


def test_the_world_is_asked_only_for_real_steps():
    asked = []

    def play(s, a):
        asked.append((s, a))
        return line(s, a)

    _, steps = dyna_q(play, 0, 6, 2, 4, 20, 0.3, 0.9, 0.2, np.random.default_rng(3))
    assert len(asked) == sum(steps)


def test_the_model_forgets_what_is_no_longer_true():
    # The only step pays 10 at first and nothing later on.
    # A model that keeps the first answer goes on dreaming.
    pay = iter([10.0] + [0.0] * 30)
    Q, _ = dyna_q(
        lambda s, a: (0, next(pay), True),
        0,
        1,
        1,
        31,
        10,
        0.5,
        0.9,
        0.0,
        np.random.default_rng(4),
    )
    assert abs(Q[0, 0]) < 1e-6


def test_thinking_saves_games():
    means = []
    for planning in (0, 30):
        runs = [
            dyna_q(line, 0, 6, 2, 6, planning, 0.1, 0.9, 0.1, np.random.default_rng(k))[
                1
            ]
            for k in range(20)
        ]
        means.append(np.mean(np.array(runs)[:, 2:]))
    assert means[1] < 0.7 * means[0] and means[1] < 7

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
ambiguity_decomposition, best_share = mod.ambiguity_decomposition, mod.best_share


def team(seed, M=4, N=30):
    rng = np.random.default_rng(seed)
    y = rng.normal(size=N)
    return y + rng.normal(size=(M, N)) * rng.uniform(0.2, 2, size=(M, 1)), y


def test_two_members_on_two_rows():
    # The team says 2 and 3. Errors: 1 and 9.
    # Members: (0 + 4) / 2 and (1 + 25) / 2... and each is 1 or 2 away.
    got = ambiguity_decomposition(
        np.array([[1.0, 1.0], [3.0, 5.0]]), np.array([1.0, 0.0])
    )
    assert (
        got == pytest.approx((5.0, 7.5, 2.5)) and [type(v) for v in got] == [float] * 3
    )


def test_the_three_numbers_agree_with_loops():
    P, y = team(0)
    s = np.array([0.1, 0.4, 0.2, 0.3])
    mean = [sum(s[m] * P[m, n] for m in range(4)) for n in range(30)]
    want = (
        sum((mean[n] - y[n]) ** 2 for n in range(30)) / 30,
        sum(s[m] * (P[m, n] - y[n]) ** 2 for m in range(4) for n in range(30)) / 30,
        sum(s[m] * (P[m, n] - mean[n]) ** 2 for m in range(4) for n in range(30)) / 30,
    )
    assert ambiguity_decomposition(P, y, s) == pytest.approx(want)


def test_the_equation_holds_with_and_without_shares():
    for seed in range(5):
        P, y = team(seed, M=5)
        s = np.random.default_rng(seed).dirichlet(np.ones(5))
        for shares in (None, s):
            error, members, apart = ambiguity_decomposition(P, y, shares)
            assert error == pytest.approx(members - apart) and apart > 0


def test_members_who_agree_have_no_ambiguity():
    P, y = team(1, M=1)
    error, members, apart = ambiguity_decomposition(np.tile(P, (3, 1)), y)
    assert apart == pytest.approx(0) and error == pytest.approx(members)


def test_the_best_share_beats_all_others():
    for seed in range(8):
        (a, b), y = team(seed, M=2)
        s = best_share(a, b, y)
        errors = [
            np.mean(((1 - t) * a + t * b - y) ** 2) for t in np.linspace(0, 1, 201)
        ]
        assert (
            0 <= s <= 1
            and np.mean(((1 - s) * a + s * b - y) ** 2) <= min(errors) + 1e-12
        )


def test_opposite_mistakes_are_shared_equally():
    y = np.array([1.0, 2.0, 5.0])
    got = best_share(y + 1, y - 1, y)
    assert got == pytest.approx(0.5) and type(got) is float
    assert best_share(y + 1, y - 3, y) == pytest.approx(0.25)


def test_a_share_stays_between_zero_and_one():
    y = np.zeros(4)
    # b makes the same mistakes as a, twice as large. A share of -1 would be best.
    assert best_share(np.ones(4), 2 * np.ones(4), y) == 0
    assert best_share(2 * np.ones(4), np.ones(4), y) == 1


def test_two_equal_models_need_no_team():
    a = np.array([1.0, 2.0])
    assert best_share(a, a.copy(), np.array([0.0, 0.0])) == 0


def test_the_predictions_stay_as_they_are():
    P, y = team(2)
    copies = P.copy(), y.copy()
    ambiguity_decomposition(P, y)
    best_share(P[0], P[1], y)
    assert np.array_equal(P, copies[0]) and np.array_equal(y, copies[1])

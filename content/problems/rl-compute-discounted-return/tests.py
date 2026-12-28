import numpy as np
import pytest
from solution import forever, horizon, returns


def test_three_steps_by_hand():
    np.testing.assert_allclose(
        returns(np.array([1.0, 2.0, 4.0]), 0.5), [1 + 1 + 1, 2 + 2, 4]
    )


def test_the_definition_gives_the_same():
    r, gamma = np.random.default_rng(0).normal(size=9), 0.8
    want = [sum(gamma**k * r[t + k] for k in range(9 - t)) for t in range(9)]
    np.testing.assert_allclose(returns(r, gamma), want)


def test_the_two_extremes_of_the_discount():
    r = np.array([3, 1, 2])
    np.testing.assert_allclose(returns(r, 0.0), [3, 1, 2])
    np.testing.assert_allclose(returns(r, 1.0), [6, 3, 2])


def test_whole_rewards_give_exact_returns():
    np.testing.assert_allclose(returns(np.array([0, 0, 1]), 0.9), [0.81, 0.9, 1])


def test_a_million_steps_take_one_pass():
    got = returns(np.ones(1_000_000), 0.99)
    assert got[0] == pytest.approx(100.0)
    assert got[-1] == 1.0


def test_a_reward_forever_has_a_finite_worth():
    assert forever(2.0, 0.9) == pytest.approx(20.0)
    assert forever(-1.0, 0.5) == pytest.approx(-2.0)
    assert forever(5.0, 0.0) == pytest.approx(5.0)


def test_a_long_game_comes_close_to_forever():
    assert returns(np.full(2000, 3.0), 0.98)[0] == pytest.approx(forever(3.0, 0.98))


def test_the_horizon_is_the_first_step_below_the_share():
    for gamma in (0.3, 0.9, 0.97, 0.999):
        for share in (0.5, 0.1, 0.01):
            n = horizon(gamma, share)
            assert gamma**n < share <= gamma ** (n - 1)
            assert type(n) is int


def test_exactly_the_share_is_not_less():
    assert horizon(0.5, share=0.25) == 3


def test_the_rewards_are_not_changed():
    r = np.array([1.0, 2.0])
    returns(r, 0.5)
    assert r.tolist() == [1, 2]

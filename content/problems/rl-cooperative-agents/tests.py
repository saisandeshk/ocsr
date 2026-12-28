import time

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
team_reward, difference_rewards = mod.team_reward, mod.difference_rewards


def test_the_week_is_the_sum_of_its_evenings():
    assert team_reward(np.array([0, 0, 2]), 4, 2.0) == pytest.approx(
        2 * np.exp(-1) + np.exp(-0.5)
    )
    assert team_reward(np.array([], int), 3, 2.0) == 0


def test_all_on_one_evening_spoil_it():
    assert (
        team_reward(np.zeros(60, int), 6, 4.0)
        < 0.001
        < team_reward(np.arange(60) % 6, 6, 4.0)
    )


def test_the_difference_is_the_week_without_somebody():
    rng = np.random.default_rng(1)
    choices = rng.integers(0, 5, 23)
    got = difference_rewards(choices, 5, 3.0)
    want = [
        team_reward(choices, 5, 3.0) - team_reward(np.delete(choices, i), 5, 3.0)
        for i in range(23)
    ]
    assert got == pytest.approx(want) and got.shape == (23,)


def test_one_guest_too_many_has_a_negative_reward():
    # The evening is best with four. The fifth one changes it by less than nothing.
    d = [difference_rewards(np.zeros(n, int), 2, 4.0)[0] for n in range(1, 8)]
    assert d[0] == pytest.approx(np.exp(-0.25)) and d[2] > 0 > d[4] > d[5]


def test_the_only_guest_makes_all_of_it():
    d = difference_rewards(np.array([3, 0, 0]), 4, 4.0)
    assert d[0] == pytest.approx(np.exp(-0.25)) and d[1] == d[2]


def test_who_helps_themselves_helps_the_team():
    rng = np.random.default_rng(2)
    for _ in range(50):
        choices = rng.integers(0, 4, 12)
        moved = choices.copy()
        moved[0] = rng.integers(0, 4)
        mine = (
            difference_rewards(moved, 4, 2.5)[0]
            - difference_rewards(choices, 4, 2.5)[0]
        )
        assert mine == pytest.approx(
            team_reward(moved, 4, 2.5) - team_reward(choices, 4, 2.5)
        )


def test_agents_learn_to_share_the_week():
    weeks = {}
    for name, reward in (
        ("team", lambda c: np.full(60, team_reward(c, 6, 4.0))),
        ("difference", lambda c: difference_rewards(c, 6, 4.0)),
    ):
        weeks[name] = np.mean(
            [team_reward(mod.learn(reward, 400, s), 6, 4.0) for s in range(3)]
        )
    assert weeks["difference"] > 6.9 > weeks["team"]


def test_a_whole_town_is_quick():
    choices = np.random.default_rng(3).integers(0, 1000, 100_000)
    start = time.thread_time()
    difference_rewards(choices, 1000, 50.0)
    assert time.thread_time() - start < 0.1

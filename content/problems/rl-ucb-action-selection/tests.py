import math
import random

import numpy as np

from _load import load_solution

ucb1 = load_solution(__file__).ucb1


def test_every_arm_is_tried_once_at_first():
    assert ucb1(lambda arm: 0.5, arms=4, rounds=4) == [0, 1, 2, 3]


def test_fewer_rounds_than_arms_are_fine():
    assert ucb1(lambda arm: 0.5, arms=5, rounds=3) == [0, 1, 2]
    assert ucb1(lambda arm: 0.5, arms=5, rounds=0) == []


def test_equal_arms_take_turns():
    assert ucb1(lambda arm: 0.5, arms=3, rounds=9) == [0, 1, 2] * 3


def test_a_single_arm_is_pulled_every_time():
    assert ucb1(lambda arm: 1.0, arms=1, rounds=6) == [0] * 6


def test_the_reward_of_each_pull_is_used_once():
    calls = []

    def pull(arm):
        calls.append(arm)
        return arm / 10

    assert ucb1(pull, arms=3, rounds=50) == calls and len(calls) == 50


def test_the_best_arm_wins_and_none_is_forgotten():
    pays = [0.2, 0.5, 0.9]
    pulled = ucb1(lambda arm: pays[arm], arms=3, rounds=1000)
    assert [pulled.count(a) for a in range(3)] == [21, 51, 928]


def test_every_choice_has_the_largest_index():
    rng = random.Random(4)
    truth = [0.3, 0.55, 0.5, 0.1]
    seen: list[list[float]] = [[] for _ in truth]
    rewards = []

    def pull(arm):
        rewards.append(float(rng.random() < truth[arm]))
        return rewards[-1]

    pulled = ucb1(pull, arms=4, rounds=400)
    for t, (arm, reward) in enumerate(zip(pulled, rewards)):
        if t >= 4:
            index = [np.mean(s) + math.sqrt(2 * math.log(t) / len(s)) for s in seen]
            assert index[arm] >= max(index) - 1e-9, f"round {t}"
        seen[arm].append(reward)


def test_bad_luck_at_the_start_is_not_the_end():
    lucky = iter([0.0] + [1.0] * 1000)
    pulled = ucb1(lambda arm: next(lucky) if arm == 1 else 0.4, arms=2, rounds=300)
    assert pulled.count(1) > 200

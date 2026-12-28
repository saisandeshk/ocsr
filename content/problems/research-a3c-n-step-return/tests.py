import time

import numpy as np
import pytest

from _load import load_solution

n_step_targets = load_solution(__file__).n_step_targets

R, V = np.array([1.0, 2.0, 4.0, 8.0]), np.array([100.0, 200.0, 300.0, 400.0, 500.0])
NEVER = np.zeros(4, bool)


def test_one_step_asks_the_critic_at_once():
    assert n_step_targets(R, V, NEVER, 0.5, 1) == pytest.approx([101, 152, 204, 258])


def test_two_steps_and_the_end_of_the_recording():
    # The last step has only one reward before the tape is over.
    assert n_step_targets(R, V, NEVER, 0.5, 2) == pytest.approx(
        [2 + 75, 4 + 100, 8 + 125, 8 + 250]
    )


def test_very_large_n_takes_all_rewards():
    want = [1 + 1 + 1 + 1 + 500 / 16, 2 + 2 + 2 + 500 / 8, 4 + 4 + 500 / 4, 8 + 500 / 2]
    assert (
        n_step_targets(R, V, NEVER, 0.5, 4)
        == pytest.approx(want)
        == n_step_targets(R, V, NEVER, 0.5, 1000)
    )


def test_nothing_comes_after_the_end_of_a_game():
    done = np.array([False, True, False, True])
    assert n_step_targets(R, V, done, 0.5, 3) == pytest.approx([2, 2, 8, 8])
    assert n_step_targets(R, V, done, 0.5, 1) == pytest.approx([101, 2, 204, 8])


def test_without_a_discount_everything_is_added():
    assert n_step_targets(R, np.zeros(5), NEVER, 1.0, 4) == pytest.approx(
        [15, 14, 12, 8]
    )


def test_it_does_what_the_sentence_says():
    rng = np.random.default_rng(1)
    T, gamma = 40, 0.8
    r, v, done = rng.normal(size=T), rng.normal(size=T + 1), rng.random(T) < 0.15
    for n in (1, 3, 7):
        want = []
        for t in range(T):
            total, k = 0.0, 0
            while k < n and t + k < T:
                total += gamma**k * r[t + k]
                k += 1
                if done[t + k - 1]:
                    break
            else:
                total += gamma**k * v[t + k]
            want.append(total)
        assert n_step_targets(r, v, done, gamma, n) == pytest.approx(want), n


def test_nothing_is_changed_and_whole_numbers_are_fine():
    r, v = np.array([1, 2, 3]), np.array([4, 5, 6, 7])
    got = n_step_targets(r, v, np.zeros(3, bool), 0.5, 2)
    assert (
        got == pytest.approx([1 + 1 + 1.5, 2 + 1.5 + 1.75, 3 + 3.5])
        and v.tolist() == [4, 5, 6, 7]
        and r.tolist() == [1, 2, 3]
    )


def test_a_long_recording_is_quick():
    rng = np.random.default_rng(2)
    start = time.thread_time()
    n_step_targets(
        rng.normal(size=100_000),
        rng.normal(size=100_001),
        rng.random(100_000) < 0.01,
        0.99,
        100,
    )
    assert time.thread_time() - start < 1.5

import time
import warnings

import numpy as np
from solution import batch_gae, normalized

rng = np.random.default_rng(0)


def alone(rewards, values, last, gamma, lam):
    """The advantages of a single answer without filler."""
    after = np.append(values[1:], last)
    delta = rewards + gamma * after - values
    n = len(rewards)
    return [
        sum((gamma * lam) ** (s - t) * delta[s] for s in range(t, n)) for t in range(n)
    ]


def batch(B=6, T=7):
    lengths = rng.integers(1, T + 1, size=B)
    return (
        rng.normal(size=(B, T)),
        rng.normal(size=(B, T)),
        lengths,
        rng.random(B) < 0.5,
        rng.normal(size=B),
    )


def test_two_short_answers_by_hand():
    rewards, values = (
        np.array([[1.0, 2.0], [3.0, 50.0]]),
        np.array([[0.5, 1.0], [2.0, 70.0]]),
    )
    got = batch_gae(
        rewards, values, np.array([2, 1]), np.array([True, True]), np.zeros(2), 1.0, 0.5
    )
    # First: surprises 1 + 1 - 0.5 and 2 - 1. Second: 3 - 2, and nothing after it.
    np.testing.assert_allclose(got, [[1.5 + 0.5, 1], [1, 0]])


def test_every_answer_gets_what_it_would_get_alone():
    rewards, values, lengths, ended, last = batch(40, 9)
    got = batch_gae(rewards, values, lengths, ended, last, 0.97, 0.9)
    for b, n in enumerate(lengths):
        want = alone(
            rewards[b, :n], values[b, :n], 0.0 if ended[b] else last[b], 0.97, 0.9
        )
        np.testing.assert_allclose(got[b, :n], want)
        np.testing.assert_array_equal(got[b, n:], 0)


def test_a_cut_off_answer_uses_the_guess_for_the_rest():
    zeros, half = np.zeros((2, 3)), np.full((2, 3), 0.5)
    got = batch_gae(
        zeros,
        half,
        np.array([3, 3]),
        np.array([True, False]),
        np.array([0.5, 0.5]),
        1.0,
        1.0,
    )
    np.testing.assert_allclose(got, [[-0.5] * 3, [0] * 3], atol=1e-12)


def test_what_stands_in_the_filler_does_not_matter():
    rewards, values, lengths, ended, last = batch()
    want = batch_gae(rewards, values, lengths, ended, last, 1.0, 0.95)
    filler = np.arange(7) >= lengths[:, None]
    for wild in (np.nan, np.inf, 1e9):
        r, v, l = rewards.copy(), values.copy(), last.copy()
        r[filler] = v[filler] = wild
        l[ended] = wild
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            np.testing.assert_allclose(
                batch_gae(r, v, lengths, ended, l, 1.0, 0.95), want
            )


def test_normalized_words_have_mean_zero_and_spread_one():
    A, lengths = rng.normal(3, 5, size=(4, 6)), np.array([6, 2, 1, 4])
    real = np.arange(6) < lengths[:, None]
    A[~real] = 0
    N = normalized(A, lengths)
    np.testing.assert_allclose([N[real].mean(), N[real].std()], [0, 1], atol=1e-12)
    np.testing.assert_array_equal(N[~real], 0)


def test_the_better_word_stays_the_better_one():
    np.testing.assert_allclose(
        normalized(np.array([[1.0, 5.0, 0.0]]), np.array([2])), [[-1, 1, 0]]
    )


def test_a_wider_batch_changes_nothing_for_the_real_words():
    A, lengths = rng.normal(size=(3, 4)), np.array([4, 2, 3])
    A[np.arange(4) >= lengths[:, None]] = 0
    wide = np.concatenate([A, np.zeros((3, 50))], axis=1)
    np.testing.assert_allclose(normalized(wide, lengths)[:, :4], normalized(A, lengths))


def test_equal_advantages_become_zero():
    A = np.array([[2.0, 2.0], [2.0, 0.0]])
    np.testing.assert_array_equal(normalized(A, np.array([2, 1])), np.zeros((2, 2)))


def test_many_answers_take_no_loop_over_rows():
    rewards, values, lengths, ended, last = batch(20_000, 64)
    begin = time.thread_time()
    batch_gae(rewards, values, lengths, ended, last, 1.0, 0.95)
    assert time.thread_time() - begin < 1.0


def test_nothing_that_is_passed_in_changes():
    given = batch()
    before = [a.copy() for a in given]
    batch_gae(*given, 0.9, 0.9)
    for now, then in zip(given, before):
        np.testing.assert_array_equal(now, then)

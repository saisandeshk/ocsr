import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
page_quantile, hedge = mod.page_quantile, mod.hedge


def test_a_page_with_one_answer_is_a_request():
    times = np.arange(1.0, 101.0)
    assert page_quantile(times, 1, 0.5) == 50 and page_quantile(times, 1, 0.99) == 99


def test_two_answers_against_all_pairs():
    rng = np.random.default_rng(1)
    times = rng.permutation(np.arange(40.0))
    pairs = np.sort(np.maximum(times[:, None], times[None, :]).ravel())
    for q in (0.1, 0.33, 0.5, 0.77, 0.95):
        assert page_quantile(times, 2, q) == pairs[math.ceil(q * 1600 - 1e-9) - 1]


def test_what_is_rare_for_one_is_normal_for_many():
    times = np.array([1.0] * 99 + [100.0])
    # 0.99 to the power of 68 is a little more than one half,
    # and to the power of 69 a little less.
    assert page_quantile(times, 68, 0.5) == 1 and page_quantile(times, 69, 0.5) == 100


def test_all_pairs_of_a_first_and_a_second_time():
    values, sent = hedge(np.array([1.0, 5.0, 20.0]), 5)
    # 1 and 5 are in time. After 20, the second one would come at 6, 10 or 25.
    assert sorted(values.tolist()) == [1, 1, 1, 5, 5, 5, 6, 10, 20]
    assert sent == pytest.approx(4 / 3)


def test_a_delay_that_is_never_reached():
    times = np.array([3.0, 1.0, 2.0])
    values, sent = hedge(times, 3)
    assert sorted(values.tolist()) == [1, 1, 1, 2, 2, 2, 3, 3, 3] and sent == 1
    assert times.tolist() == [3, 1, 2]


def test_two_requests_at_once():
    times = np.array([4.0, 8.0])
    values, sent = hedge(times, 0)
    assert sorted(values.tolist()) == [4, 4, 4, 8] and sent == 2


def test_the_tail_against_the_formula():
    rng = np.random.default_rng(2)
    times = rng.exponential(10, 500)
    values, sent = hedge(times, 12)
    assert values.shape == (250_000,) and sent == pytest.approx(1 + (times > 12).mean())
    for t in (5.0, 12.5, 20.0, 37.0):
        want = (times > t).mean() * ((times > t - 12).mean() if t > 12 else 1)
        assert (values > t).mean() == pytest.approx(want, abs=1e-9)


def test_against_requests_that_are_drawn():
    rng = np.random.default_rng(3)
    times = np.concatenate([rng.normal(10, 2, 950), rng.normal(200, 20, 50)])
    a, b = rng.choice(times, (2, 200_000))
    drawn = np.where(a <= 15, a, np.minimum(a, 15 + b))
    values, _ = hedge(times, 15)
    assert (values <= 40).mean() == pytest.approx((drawn <= 40).mean(), abs=0.002)
    pages = drawn.reshape(-1, 20).max(axis=1)
    t = page_quantile(values, 20, 0.9)
    assert (pages <= t).mean() == pytest.approx(0.9, abs=0.015)

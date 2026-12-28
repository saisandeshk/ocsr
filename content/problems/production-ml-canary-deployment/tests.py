import math

import numpy as np

from _load import load_solution

canary = load_solution(__file__).canary


def test_much_data_and_equal_rates_let_it_go():
    assert canary(1000, 100_000, 1000, 100_000, 0.005) == "go"


def test_little_data_says_nothing():
    assert canary(10, 1000, 1, 100, 0.005) == "wait"


def test_a_clear_loss_is_taken_back():
    assert canary(100, 10_000, 40, 500, 0.005) == "back"


def test_no_mistakes_in_a_few_requests_are_no_proof():
    assert canary(0, 20, 0, 20, 0.05) == "wait"
    assert (
        canary(0, 0, 0, 0, 0.5)
        == canary(5, 100, 0, 0, 0.5)
        == canary(0, 0, 5, 100, 0.5)
        == "wait"
    )


def test_a_bit_worse_but_within_the_margin_may_go():
    # 1.0 % against 1.2 % with a million each: surely worse,
    # and surely by less than half a point.
    assert canary(10_000, 1_000_000, 12_000, 1_000_000, 0.005) == "go"
    assert canary(10_000, 1_000_000, 12_000, 1_000_000, 0.001) == "back"


def test_a_better_model_may_go_early():
    assert canary(300, 1000, 100, 1000, 0.01) == "go"


def test_the_words_follow_from_the_two_ends_of_the_interval():
    rng = np.random.default_rng(0)
    seen = set()
    for _ in range(2000):
        n_old, n_new = (int(n) for n in rng.integers(1, 5000, 2))
        bad_old, bad_new = (
            int(rng.binomial(n_old, 0.05)),
            int(rng.binomial(n_new, rng.uniform(0.02, 0.1))),
        )
        p, q = (bad_old + 1) / (n_old + 2), (bad_new + 1) / (n_new + 2)
        reach = 1.96 * math.sqrt(p * (1 - p) / (n_old + 2) + q * (1 - q) / (n_new + 2))
        want = "go" if q - p + reach < 0.02 else "back" if q - p - reach > 0 else "wait"
        assert canary(bad_old, n_old, bad_new, n_new, 0.02) == want
        seen.add(want)
    assert seen == {"go", "back", "wait"}


def test_a_model_beyond_the_margin_rarely_gets_through():
    rng = np.random.default_rng(1)
    got = [
        canary(
            int(rng.binomial(9500, 0.02)),
            9500,
            int(rng.binomial(2000, 0.03)),
            2000,
            0.01,
        )
        for _ in range(2000)
    ]
    assert got.count("go") / 2000 < 0.05

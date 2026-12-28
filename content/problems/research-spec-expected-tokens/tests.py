import random

import pytest
from _load import load_solution

expected_tokens_accepted = load_solution(__file__).expected_tokens_accepted


def test_a_single_drafted_token():
    # Half of the time one token, half of the time two.
    assert expected_tokens_accepted(0.5, 1) == pytest.approx(1.5)


def test_three_places_by_hand():
    # 0.2 of the time 1 token, 0.8 * 0.2 of the time 2, 0.64 of the time 3.
    assert expected_tokens_accepted(0.8, 2) == pytest.approx(
        0.2 * 1 + 0.16 * 2 + 0.64 * 3
    )


def test_if_nothing_is_kept_one_token_is_left():
    assert expected_tokens_accepted(0.0, 4) == pytest.approx(1.0)
    assert expected_tokens_accepted(0, 0) == pytest.approx(1.0)


def test_if_everything_is_kept():
    assert expected_tokens_accepted(1.0, 4) == pytest.approx(5.0)
    assert expected_tokens_accepted(1, 7) == pytest.approx(8.0)


def test_almost_everything_is_kept():
    # 1 + a + a^2 + a^3 with a = 1 - 1e-12 is 4 - 6e-12.
    assert expected_tokens_accepted(1 - 1e-12, 3) == pytest.approx(4.0, abs=1e-9)


def test_without_a_draft_it_is_the_large_model_alone():
    assert expected_tokens_accepted(0.7, 0) == pytest.approx(1.0)


def test_a_long_draft_comes_near_its_limit():
    assert expected_tokens_accepted(0.5, 60) == pytest.approx(2.0)
    assert expected_tokens_accepted(0.8, 200) == pytest.approx(5.0)


def test_it_agrees_with_a_simulation():
    rng = random.Random(1)
    for alpha, gamma in ((0.6, 3), (0.9, 6)):
        total = 0
        for _ in range(20000):
            kept = 0
            while kept < gamma and rng.random() < alpha:
                kept += 1
            total += kept + 1
        assert expected_tokens_accepted(alpha, gamma) == pytest.approx(
            total / 20000, rel=0.02
        )


def test_the_result_is_a_float():
    assert type(expected_tokens_accepted(0.5, 1)) is float
    assert type(expected_tokens_accepted(1, 2)) is float

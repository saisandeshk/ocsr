import pytest
from _load import load_solution

_module = load_solution(__file__)
Chip, Model = _module.Chip, _module.Model
request_seconds = _module.request_seconds
better_upgrade = _module.better_upgrade

# 100 operations and 10 bytes in a second.
# Weights of 40 bytes, 50 operations and 2 bytes of cache for a token.
CHIP, MODEL = Chip(100.0, 10.0), Model(40.0, 50.0, 2.0)


def test_a_long_prompt_waits_for_the_arithmetic():
    assert request_seconds(CHIP, MODEL, 20, 1)[0] == pytest.approx(10.0)


def test_a_short_prompt_waits_for_the_weights():
    assert request_seconds(CHIP, MODEL, 3, 1)[0] == pytest.approx(4.0)


def test_the_first_token_comes_out_of_the_prefill():
    assert request_seconds(CHIP, MODEL, 20, 1)[1] == 0


def test_a_step_reads_the_weights_and_the_cache():
    # 40 bytes and 5 tokens of 2 bytes, then 6 tokens.
    assert request_seconds(CHIP, MODEL, 5, 2)[1] == pytest.approx(5.0)
    assert request_seconds(CHIP, MODEL, 5, 3)[1] == pytest.approx(5.0 + 5.2)


def test_the_cache_grows_with_the_answer():
    got = request_seconds(CHIP, MODEL, 100, 50)[1]
    assert got == pytest.approx(sum((40 + 2 * (100 + k)) / 10 for k in range(49)))


def test_a_step_can_be_limited_by_arithmetic_too():
    slow = Chip(5.0, 1000.0)
    assert request_seconds(slow, MODEL, 1, 4)[1] == pytest.approx(30.0)


def test_the_steps_can_change_from_one_limit_to_the_other():
    # Arithmetic takes 0.5 s for a token.
    # Reading takes 0.4 s with 20 tokens in the cache, and 0.6 s with 40.
    chip = Chip(100.0, 200.0)
    got = request_seconds(chip, MODEL, 20, 22)[1]
    assert got == pytest.approx(
        sum(max(0.5, (40 + 2 * n) / 200) for n in range(20, 41))
    )
    assert got > 21 * 0.5


def test_which_upgrade_helps_more():
    assert better_upgrade(CHIP, MODEL, 200, 1) == "arithmetic"
    assert better_upgrade(CHIP, MODEL, 5, 200) == "memory"


def test_it_is_the_whole_request_that_counts():
    # The prefill takes 50 s, and a step about 24 s.
    assert better_upgrade(CHIP, MODEL, 100, 2) == "arithmetic"
    assert better_upgrade(CHIP, MODEL, 100, 4) == "memory"


def test_if_both_help_equally_it_is_memory():
    # The prefill takes 4 s in both ways, and neither upgrade alone makes it shorter.
    assert better_upgrade(Chip(100.0, 10.0), Model(40.0, 100.0, 0.0), 4, 1) == "memory"

import pytest
from _load import load_solution

_module = load_solution(__file__)
Gpu, Model = _module.Gpu, _module.Model
step_seconds = _module.step_seconds
largest_batch = _module.largest_batch

# Reads 10 bytes and does 100 operations per second, and has room for 200 bytes.
GPU = Gpu(100, 10, 200)
# 40 bytes of weights, 25 operations and 2 bytes of cache for each token.
MODEL = Model(40, 25, 2)


def test_a_step_reads_the_weights_once_and_every_cache():
    # 40 + 3 * 5 * 2 bytes.
    assert step_seconds(GPU, MODEL, 3, 5) == pytest.approx(7.0)


def test_a_step_can_wait_for_the_arithmetic():
    # (40 + 60 * 2) / 10 seconds of reading, against 60 * 25 / 100 of arithmetic.
    assert step_seconds(GPU, MODEL, 60, 1) == pytest.approx(16.0)
    assert step_seconds(GPU, MODEL, 400, 1) == pytest.approx(100.0)


def test_the_memory_is_full_before_the_time_is_up():
    # Each conversation takes 32 bytes, and 160 are free.
    assert largest_batch(GPU, MODEL, 16, 1000) == (5, "memory")
    assert largest_batch(GPU, MODEL, 17, 1000) == (4, "memory")


def test_the_time_is_up_before_the_memory_is_full():
    # 100 bytes in 10 seconds: 60 for caches of 20.
    assert largest_batch(GPU, MODEL, 10, 10) == (3, "time")
    assert largest_batch(GPU, MODEL, 10, 9.9) == (2, "time")


def test_if_both_limits_are_broken_it_is_the_memory():
    # A sixth conversation would need 232 bytes and 23.2 seconds.
    assert largest_batch(GPU, MODEL, 16, 20) == (5, "memory")


def test_not_even_one_conversation():
    assert largest_batch(GPU, MODEL, 81, 1000) == (0, "memory")
    assert largest_batch(GPU, MODEL, 1, 4) == (0, "time")
    assert largest_batch(GPU, Model(300, 1, 1), 1, 1000) == (0, "memory")


def test_arithmetic_can_set_the_limit():
    # Without much cache, 8 tokens take 2 seconds.
    assert largest_batch(Gpu(100, 1000, 1e6), MODEL, 1, 2.0) == (8, "time")


def test_the_total_grows_and_every_single_one_gets_slower():
    steps = [step_seconds(GPU, MODEL, b, 4) for b in (1, 2, 4, 8, 16)]
    assert steps == sorted(steps)
    totals = [b / t for b, t in zip((1, 2, 4, 8, 16), steps)]
    assert (
        totals == sorted(totals) and totals[-1] < 10 / 8
    )  # what the reading of the caches allows


def test_many_short_conversations():
    gpu, model = Gpu(1e15, 3e12, 80e9), Model(14e9, 14e9, 1e5)
    batch, why = largest_batch(gpu, model, 200, 1.0)
    assert batch == int(66e9 / 2e7) and why == "memory"

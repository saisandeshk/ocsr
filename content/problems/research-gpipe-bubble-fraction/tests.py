import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
finish_times = _module.finish_times
bubble = _module.bubble


def test_a_single_stage_is_never_idle():
    assert np.allclose(finish_times([2.0], 3), [[2.0, 4.0, 6.0]])
    assert bubble([2.0], 3) == pytest.approx(0.0)


def test_one_micro_batch_keeps_one_stage_busy():
    assert np.allclose(finish_times([1.0, 2.0, 3.0], 1), [[1.0], [3.0], [6.0]])
    assert bubble([1.0] * 5, 1) == pytest.approx(0.8)


def test_a_slow_stage_behind_a_fast_one():
    # The second stage is busy when the second micro-batch arrives.
    assert np.allclose(finish_times([1.0, 3.0], 3), [[1, 2, 3], [4, 7, 10]])


def test_a_fast_stage_behind_a_slow_one():
    # The second stage waits for every micro-batch.
    assert np.allclose(finish_times([3.0, 1.0], 3), [[3, 6, 9], [4, 7, 10]])


def test_equal_stages_follow_the_formula():
    for p in (1, 2, 4, 9):
        for m in (1, 3, 8, 40):
            assert finish_times([0.5] * p, m)[-1, -1] == pytest.approx(
                0.5 * (m + p - 1)
            )
            assert bubble([0.5] * p, m) == pytest.approx(
                (p - 1) / (m + p - 1), abs=1e-12
            )


def test_uneven_stages_go_at_the_pace_of_the_slowest():
    rng = np.random.default_rng(0)
    for _ in range(30):
        t, m = (
            rng.uniform(0.1, 3, size=rng.integers(1, 8)).tolist(),
            int(rng.integers(1, 15)),
        )
        assert finish_times(t, m)[-1, -1] == pytest.approx(sum(t) + (m - 1) * max(t))


def test_the_idle_share_with_one_slow_stage():
    # Stages of 1, 1 and 4 seconds, 2 micro-batches: 12 busy seconds of 3 * 10.
    assert bubble([1.0, 4.0, 1.0], 2) == pytest.approx(1 - 12 / 30)


def test_more_micro_batches_do_not_help_against_a_slow_stage():
    assert bubble([1.0, 2.0], 3000) == pytest.approx(0.25, abs=1e-3)


def test_the_shape_and_the_type_of_the_results():
    assert finish_times([1.0, 2.0, 3.0], 5).shape == (3, 5)
    assert type(bubble([1.0, 2.0, 3.0], 5)) is float

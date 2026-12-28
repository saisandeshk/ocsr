import pytest
from _load import load_solution

_module = load_solution(__file__)
step_seconds = _module.step_seconds
best_micro = _module.best_micro


def test_one_stage_pays_the_arithmetic_and_the_fixed_price():
    assert step_seconds(1, 4, 8.0, 0.5) == pytest.approx(8.0 + 4 * 0.5)


def test_one_micro_batch_goes_through_all_stages():
    assert step_seconds(5, 1, 8.0, 0.5) == pytest.approx(5 * 8.5)


def test_it_agrees_with_a_pipeline_that_is_walked_through():
    for p, m, t, h in ((3, 4, 6.0, 0.25), (6, 2, 1.0, 0.0), (2, 9, 3.0, 1.0)):
        done = [0.0] * p
        for _ in range(m):
            arrived = 0.0
            for s in range(p):
                done[s] = arrived = max(arrived, done[s]) + t / m + h
        assert step_seconds(p, m, t, h) == pytest.approx(done[-1])


def test_the_best_number_in_the_middle():
    # (m + 3) * (4 / m + 1)
    assert [step_seconds(4, m, 4.0, 1.0) for m in (1, 2, 4, 8)] == pytest.approx(
        [20.0, 15.0, 14.0, 16.5]
    )
    assert best_micro(4, 16, 4.0, 1.0) == 4


def test_only_divisors_of_the_batch_are_possible():
    # The root of 4 * 9 / 1 is 6, but 6 does not divide 40.
    # 5 takes 25.2 seconds, and 8 takes 25.5.
    assert best_micro(5, 40, 9.0, 1.0) == 5
    assert best_micro(5, 7, 9.0, 1.0) == 7


def test_without_a_fixed_price_as_fine_as_possible():
    assert best_micro(4, 48, 1.0, 0.0) == 48


def test_a_single_stage_does_not_cut_at_all():
    assert best_micro(1, 48, 1.0, 0.1) == 1


def test_of_equal_numbers_the_smallest():
    # (m + 2) * (3 / m + 1) is 12, 10, 10 and 12 for 1, 2, 3 and 6.
    assert step_seconds(3, 2, 3.0, 1.0) == step_seconds(3, 3, 3.0, 1.0) == 10.0
    assert best_micro(3, 6, 3.0, 1.0) == 2
    # With one stage and no fixed price, every number is as good as any other.
    assert best_micro(1, 8, 1.0, 0.0) == 1


def test_more_stages_ask_for_more_micro_batches():
    best = [best_micro(p, 4096, 10.0, 0.01) for p in (2, 5, 17, 65)]
    assert best == [32, 64, 128, 256]

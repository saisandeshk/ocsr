import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
level_after = _module.level_after
highest_level = _module.highest_level
days_until = _module.days_until


def test_three_days_by_hand():
    # 100, then 50 + 100, then 75 + 100.
    assert [level_after(100, 0.5, d) for d in (1, 2, 3)] == [100, 150, 175]


def test_no_day_no_level():
    assert level_after(80, 0.3, 0) == 0


def test_agrees_with_adding_day_by_day():
    for kept in (0.0, 0.1, 0.6, 0.95, 1.0, 1.2):
        level = 0.0
        for day in range(1, 40):
            level = level * kept + 7.5
            assert np.isclose(level_after(7.5, kept, day), level), (kept, day)


def test_the_level_goes_to_the_highest_one():
    for kept in (0.0, 0.25, 0.9):
        assert np.isclose(level_after(20, kept, 100_000), highest_level(20, kept))
    assert np.isclose(highest_level(20, 0.9), 200)


def test_without_any_loss_there_is_no_highest_level():
    assert level_after(3, 1, 100_000) == 300_000
    for kept in (1, 1.0, 1.5):
        with pytest.raises(ValueError):
            highest_level(20, kept)


def test_the_first_day_that_is_enough():
    # What is missing halves each day: 1/2, 1/4, 1/8, ...
    assert [days_until(0.5, s) for s in (0.4, 0.5, 0.51, 0.75, 0.76, 0.99)] == [
        1,
        1,
        2,
        2,
        3,
        7,
    ]


def test_a_share_that_is_met_exactly_needs_no_further_day():
    for kept in (0.1, 0.2, 0.3, 0.7):
        for day in range(1, 6):
            assert days_until(kept, 1 - kept**day) == day, (kept, day)


def test_the_day_before_was_not_enough():
    for kept in (0.05, 0.6, 0.93, 0.999):
        for share in (0.1, 0.5, 0.95, 0.9999):
            day = days_until(kept, share)
            assert 1 - kept**day >= share - 1e-8 and (
                day == 1 or 1 - kept ** (day - 1) < share
            ), (kept, share)


def test_if_nothing_is_kept_the_first_day_is_enough():
    day = days_until(0.0, 0.99)
    assert day == 1 and isinstance(day, int)

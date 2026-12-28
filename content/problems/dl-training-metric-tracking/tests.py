import math

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
MetricTracker = _module.MetricTracker


def tracker(*values):
    """A tracker with these values under "loss"."""
    t = MetricTracker()
    for value in values:
        t.record("loss", value)
    return t


def test_the_history_keeps_the_order():
    assert tracker(3.0, 1.0, 2.0).get_history("loss") == [3, 1, 2]


def test_every_metric_has_its_own_history():
    t = tracker(1.0)
    t.record("accuracy", 0.9)
    t.record("loss", 0.5)
    assert t.get_history("loss") == [1, 0.5]
    assert t.get_history("accuracy") == [0.9]


def test_a_name_without_values():
    t = MetricTracker()
    assert t.get_history("loss") == []
    assert t.moving_average("loss", 3) == []
    assert t.best("loss") is None


def test_the_average_looks_back():
    assert np.allclose(
        tracker(2.0, 4.0, 6.0, 8.0).moving_average("loss", 2), [2, 3, 5, 7]
    )
    # A centered window would already see the 9 one step earlier.
    assert np.allclose(
        tracker(0.0, 0.0, 9.0, 0.0, 0.0, 0.0).moving_average("loss", 3),
        [0, 0, 3, 3, 3, 0],
    )


def test_the_narrowest_and_the_widest_window():
    t = tracker(5.0, 3.0, 10.0)
    assert np.allclose(t.moving_average("loss", 1), [5, 3, 10])
    assert np.allclose(t.moving_average("loss", 100), [5, 4, 6])


def test_the_best_is_the_smallest_or_the_largest():
    t = tracker(3.0, 1.0, 4.0, 1.5)
    assert t.best("loss") == 1
    assert t.best("loss", mode="max") == 4


def test_the_best_is_never_nan():
    for values in ([math.nan, 2.0, 1.0], [1.0, math.nan, 2.0], [2.0, 1.0, math.nan]):
        assert tracker(*values).best("loss") == 1
        assert tracker(*values).best("loss", "max") == 2
    assert tracker(math.nan).best("loss") is None


def test_a_nan_leaves_the_window_again():
    got = tracker(1.0, math.nan, 3.0, 5.0, 7.0).moving_average("loss", 2)
    assert np.allclose(got, [1, math.nan, math.nan, 4, 6], equal_nan=True)


def test_an_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        tracker(1.0).best("loss", mode="lowest")


def test_a_recorded_array_may_change_later():
    loss = np.array([4.0])
    t = tracker(loss, np.float32(0.5), np.array(2.0), 1)
    loss[0] = 100.0
    assert t.get_history("loss") == [4, 0.5, 2, 1]
    assert all(type(value) is float for value in t.get_history("loss"))


def test_the_list_that_you_get_is_your_own():
    t = tracker(1.0, 2.0)
    t.get_history("loss").clear()
    t.get_history("other").append(5.0)
    assert t.get_history("loss") == [1, 2]
    assert t.get_history("other") == []

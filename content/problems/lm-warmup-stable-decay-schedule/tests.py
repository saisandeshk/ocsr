import numpy as np
import pytest

from _load import load_solution

wsd = load_solution(__file__).wsd


def test_the_way_up_ends_at_the_peak():
    got = wsd(6, peak=2.0, warmup=4, low=0.0)
    assert got.dtype == float and np.allclose(got, [0.5, 1, 1.5, 2, 2, 2])


def test_without_a_warmup_it_starts_at_full_speed():
    assert np.allclose(wsd(3, 0.5, warmup=0, low=0), 0.5)


def test_the_way_down_ends_at_the_low_rate():
    got = wsd(8, peak=1.0, warmup=0, low=0.2, landing=2, decay=4)
    assert np.allclose(got, [1, 1, 0.8, 0.6, 0.4, 0.2, 0.2, 0.2])


def test_a_landing_of_a_single_step():
    assert np.allclose(wsd(4, 1.0, 0, 0.1, landing=2, decay=1), [1, 1, 0.1, 0.1])


def test_a_landing_changes_nothing_before_it():
    whole = wsd(100, 3e-4, 10, 0)
    for landing in (10, 37, 90):
        assert np.array_equal(
            wsd(100, 3e-4, 10, 0, landing=landing, decay=7)[:landing], whole[:landing]
        )


def test_the_steps_can_end_in_every_part():
    assert np.allclose(wsd(2, 1.0, 4, 0), [0.25, 0.5]) and wsd(0, 1.0, 4, 0).shape == (
        0,
    )
    assert np.allclose(wsd(3, 1.0, 0, 0, landing=1, decay=10), [1, 0.9, 0.8])


def test_it_can_land_right_after_the_warmup():
    assert np.allclose(wsd(4, 1.0, 2, 0, landing=2, decay=2), [0.5, 1, 0.5, 0])


def test_it_can_land_from_the_first_step_on():
    assert np.allclose(wsd(4, 1.0, 0, 0, landing=0, decay=2), [0.5, 0, 0, 0])


def test_an_impossible_landing_is_refused():
    with pytest.raises(ValueError):
        wsd(10, 1.0, 0, 0, landing=0)
    with pytest.raises(ValueError):
        wsd(10, 1.0, 5, 0, landing=4, decay=2)
    with pytest.raises(ValueError):
        wsd(10, 1.0, 5, 0, landing=6)

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
grid = _module.grid


def test_steps_that_are_exact():
    got = grid(0, 2, 0.5)
    assert got.tolist() == [0.0, 0.5, 1.0, 1.5] and got.dtype == np.float64


def test_the_end_that_arange_includes():
    assert np.allclose(grid(1.0, 1.3, 0.1), [1.0, 1.1, 1.2])


def test_an_end_between_two_values():
    assert np.allclose(grid(0, 1, 0.3), [0, 0.3, 0.6, 0.9]) and np.allclose(
        grid(0, 1, 0.6), [0, 0.6]
    )


def test_the_length_is_always_right():
    for start in (0.0, 1.0, -3.7, 1000.1):
        for step in (0.1, 0.07, 1 / 3, 1e-6, 1e6):
            for count in range(1, 120):
                assert len(grid(start, start + count * step, step)) == count


def test_what_counts_as_the_end():
    # The last value, 3, is 0.0005 and 0.002 steps before the end.
    assert len(grid(0, 3.0005, 1)) == 3 and len(grid(0, 3.002, 1)) == 4
    assert len(grid(0, 3.0005e-6, 1e-6)) == 3 and len(grid(0, 3.002e-6, 1e-6)) == 4


def test_values_that_go_down():
    assert np.allclose(grid(1, 0, -0.25), [1, 0.75, 0.5, 0.25]) and np.allclose(
        grid(0.3, 0, -0.1), [0.3, 0.2, 0.1]
    )


def test_the_wrong_direction_is_empty():
    for got in (grid(2, 1, 0.5), grid(1, 2, -0.5), grid(1, 1, 0.5)):
        assert got.shape == (0,)


def test_a_step_of_nothing():
    with pytest.raises(ValueError):
        grid(0, 1, 0)


def test_errors_do_not_add_up():
    i = np.arange(1_000_000)
    assert np.abs(grid(0.0, 100_000, 0.1) - i / 10).max() < 1e-9
    # Floats near 1e8 lie 1.5e-8 apart. np.arange is off by 6e-3 here.
    assert np.abs(grid(1e8, 1e8 + 100_000, 0.1) - (1e8 + i / 10)).max() < 1e-7


def test_whole_numbers_become_floats():
    got = grid(0, 6, 2)
    assert got.tolist() == [0, 2, 4] and got.dtype == np.float64

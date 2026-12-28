import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
hard_sigmoid, largest_gap = _module.hard_sigmoid, _module.largest_gap


def test_the_line_in_the_middle():
    # x / 5 + 1/2
    assert np.allclose(
        hard_sigmoid(np.array([-2.0, -1.0, 0.0, 1.0, 2.0])), [0.1, 0.3, 0.5, 0.7, 0.9]
    )


def test_it_reaches_its_limits_at_the_width():
    assert np.allclose(hard_sigmoid(np.array([-2.5, 2.5])), [0, 1])


def test_beyond_the_width_it_stays():
    assert np.array_equal(
        hard_sigmoid(np.array([-1000.0, -2.6, 2.6, 1000.0])), [0, 0, 1, 1]
    )


def test_the_width_can_be_chosen():
    # With width 3, as in PyTorch: x / 6 + 1/2.
    assert np.allclose(
        hard_sigmoid(np.array([-3.0, -1.5, 0.0, 1.5, 6.0]), width=3),
        [0, 0.25, 0.5, 0.75, 1],
    )


def test_a_batch_keeps_its_shape():
    assert np.allclose(
        hard_sigmoid(np.array([[0.0, 5.0], [-5.0, 1.0], [2.0, 0.0]])),
        [[0.5, 1], [0, 0.7], [0.9, 0.5]],
    )


@pytest.mark.parametrize("width", [0.5, 1, 2, 2.5])
def test_a_narrow_line_is_furthest_off_at_its_end(width):
    # There the line is at 1 and the sigmoid still below it.
    gap = largest_gap(width)
    assert abs(gap - (1 - 1 / (1 + np.exp(-width)))) < 5e-5
    assert isinstance(gap, float)


@pytest.mark.parametrize("width", [3, 5, 20])
def test_a_wide_line_is_furthest_off_on_the_way(width):
    # The gap is largest where both have the same slope: s (1 - s) = 1 / (2 width),
    # at x = log(s / (1 - s)).
    s = (1 + np.sqrt(1 - 2 / width)) / 2
    x = np.log(s / (1 - s))
    assert abs(largest_gap(width) - (s - (x / (2 * width) + 0.5))) < 5e-5


def test_the_array_stays_as_it_was():
    x = np.array([-9.0, 9.0])
    hard_sigmoid(x)
    assert np.array_equal(x, [-9, 9])

from math import exp, inf, pi, sqrt
from statistics import NormalDist

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
share_between = _module.share_between
exceeded_by = _module.exceeded_by


def by_adding_up(low, high, mean, sd):
    """The area from many narrow strips, measured in their middle."""
    edges = np.linspace(low, high, 200_001)
    x = (edges[1:] + edges[:-1]) / 2
    return float(
        np.sum(np.exp(-((x - mean) ** 2) / (2 * sd**2)))
        * (edges[1] - edges[0])
        / (sd * sqrt(2 * pi))
    )


def test_half_of_all_values_lie_above_the_mean():
    got = share_between(5, inf, 5, 2)
    assert got == pytest.approx(0.5) and isinstance(got, float)
    assert share_between(-inf, inf, 5, 2) == pytest.approx(1)


def test_one_two_and_three_standard_deviations():
    got = [share_between(100 - 15 * k, 100 + 15 * k, 100, 15) for k in (1, 2, 3)]
    assert got == pytest.approx([0.682689, 0.954500, 0.997300], abs=1e-6)


def test_agrees_with_the_area_of_many_strips():
    for low, high in ((1, 4), (-2, 0.5), (3.5, 9), (-7, -6)):
        want = by_adding_up(low, high, 1.5, 2)
        assert share_between(low, high, 1.5, 2) == pytest.approx(
            want, rel=1e-8, abs=0
        ), low


def test_tiny_areas_on_both_sides():
    # For a large z, the area is close to exp(-z^2 / 2) / (z sqrt(2 pi)) *
    # (1 - 1/z^2 + 3/z^4 - 15/z^6 + 105/z^8).
    for z in (20, 30):
        series = 1 - z**-2 + 3 * z**-4 - 15 * z**-6 + 105 * z**-8
        want = exp(-z * z / 2) / (z * sqrt(2 * pi)) * series
        assert share_between(z, inf, 0, 1) == pytest.approx(want, rel=1e-8, abs=0), z
        assert share_between(-inf, -z, 0, 1) == pytest.approx(want, rel=1e-8, abs=0), z


def test_a_narrow_strip_far_out():
    want = pytest.approx(by_adding_up(10, 10.5, 0, 1), rel=1e-8, abs=0)
    assert (
        share_between(10, 10.5, 0, 1) == want
        and share_between(-10.5, -10, 0, 1) == want
    )


def test_neighboring_areas_add_up():
    whole = share_between(-1, 3, 0.2, 1.3)
    parts = share_between(-1, 0.2, 0.2, 1.3) + share_between(0.2, 3, 0.2, 1.3)
    assert parts == pytest.approx(whole) and share_between(2, 2, 0, 1) == 0


def test_the_value_that_a_share_exceeds():
    for share in (1e-9, 0.001, 0.05, 0.5, 0.9, 1 - 1e-9):
        want = NormalDist(176, 7).inv_cdf(1 - share)
        assert exceeded_by(share, 176, 7) == pytest.approx(want, abs=7e-6), share


def test_there_and_back_again():
    for x in (150.0, 176.0, 190.0):
        assert exceeded_by(share_between(x, inf, 176, 7), 176, 7) == pytest.approx(
            x, abs=7e-6
        )

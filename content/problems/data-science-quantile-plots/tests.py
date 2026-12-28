import numpy as np
import pytest
from scipy import stats

from _load import load_solution

mod = load_solution(__file__)
against_bell, line = mod.against_bell, mod.line


def test_three_values_and_their_places():
    z, values = against_bell(np.array([7.0, 1.0, 4.0]))
    assert values.tolist() == [1, 4, 7] and z == pytest.approx(
        stats.norm.ppf([1 / 6, 0.5, 5 / 6])
    )


def test_one_value_stands_in_the_middle():
    z, values = against_bell(np.array([42.0]))
    assert z == pytest.approx([0], abs=1e-12) and values.tolist() == [42]


def test_the_places_are_symmetric_and_grow():
    z, _ = against_bell(np.random.default_rng(1).normal(size=501))
    assert (
        z == pytest.approx(-z[::-1], abs=1e-9)
        and (np.diff(z) > 0).all()
        and z[0] == pytest.approx(stats.norm.ppf(0.5 / 501))
    )


def test_a_perfect_bell_gives_its_mean_and_spread():
    z = stats.norm.ppf((np.arange(400) + 0.5) / 400)
    assert line(*against_bell(10 + 3 * z[::-1])) == pytest.approx((10, 3))


def test_the_line_goes_through_the_quartiles():
    x = np.random.default_rng(2).gamma(2, size=333)
    z, values = against_bell(x)
    middle, spread = line(z, values)
    for share in (25, 75):
        assert middle + spread * np.percentile(z, share) == pytest.approx(
            np.percentile(values, share)
        )


def test_wild_ends_do_not_move_the_line():
    x = np.random.default_rng(3).normal(size=1000)
    wild = np.where(np.abs(x) > 2, x * 100, x)
    assert line(*against_bell(wild)) == pytest.approx(line(*against_bell(x)))


def test_the_values_that_are_passed_in_stay():
    x = np.array([3.0, 1.0, 2.0])
    against_bell(x)
    assert x.tolist() == [3, 1, 2]

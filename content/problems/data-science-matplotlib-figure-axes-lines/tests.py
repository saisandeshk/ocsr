import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
growth_chart, doubling_time = mod.growth_chart, mod.doubling_time


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close("all")


def test_one_line_for_each_series_in_order(ax):
    days = np.array([0, 2, 5])
    growth_chart(ax, days, {"b": np.array([1, 2, 4]), "a": np.array([30, 20, 10])})
    assert [x.get_label() for x in ax.lines] == ["b", "a"]
    assert ax.lines[1].get_xdata().tolist() == [0, 2, 5] and ax.lines[
        1
    ].get_ydata().tolist() == [30, 20, 10]


def test_the_axis_is_logarithmic_and_labeled(ax):
    growth_chart(ax, np.arange(3), {"x": np.array([1, 10, 100])})
    assert ax.get_yscale() == "log" and ax.get_xscale() == "linear"
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("day", "people")


def test_the_legend_names_all_lines(ax):
    growth_chart(ax, np.arange(2), {"one": np.array([1, 2]), "two": np.array([2, 1])})
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["one", "two"]


def test_it_draws_only_where_it_is_told_to():
    fig, (left, right) = plt.subplots(1, 2)
    before = plt.get_fignums()
    growth_chart(left, np.arange(2), {"x": np.array([1, 2])})
    assert (
        len(left.lines) == 1 and len(right.lines) == 0 and plt.get_fignums() == before
    )
    plt.close("all")


def test_values_that_double_each_day():
    days = np.arange(6)
    assert doubling_time(days, 3.0 * 2**days) == pytest.approx(1)
    assert doubling_time(days, 100 * 4.0**days) == pytest.approx(0.5)


def test_the_size_and_the_start_do_not_matter():
    days = np.array([10.0, 13.0, 19.0])
    values = 5 * 1.1**days
    assert doubling_time(days, values) == pytest.approx(np.log(2) / np.log(1.1))
    assert doubling_time(days + 100, 7 * values) == pytest.approx(
        doubling_time(days, values)
    )


def test_falling_values_have_a_negative_time():
    # Half after each day: it "doubles" in minus one day.
    assert doubling_time(np.arange(4), 8 * 0.5 ** np.arange(4)) == pytest.approx(-1)


def test_uneven_growth_is_fitted_to_the_logarithms():
    values = np.array([1.0, 4.0, 4.0, 16.0])
    # Logarithms in units of ln 2: 0, 2, 2, 4. The slope of the best line is 1.2.
    assert doubling_time(np.arange(4), values) == pytest.approx(1 / 1.2)

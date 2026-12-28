import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
band, draw_band = mod.band, mod.draw_band


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close("all")


RUNS = np.array([[1.0, 10.0], [3.0, 10.0], [5.0, 13.0], [7.0, 11.0]])


def test_the_mean_is_over_the_runs():
    mean, low, high = band(RUNS, "spread")
    assert mean.tolist() == [4, 11] and low.shape == high.shape == (2,)


def test_the_spread_divides_by_one_less():
    # The squares add up to 20, and 20 / 3 is the variance.
    mean, low, high = band(RUNS, "spread")
    assert (high - mean)[0] == pytest.approx(np.sqrt(20 / 3)) and (mean - low)[
        0
    ] == pytest.approx(np.sqrt(20 / 3))


def test_the_uncertainty_of_the_mean():
    mean, low, high = band(RUNS, "mean")
    assert (high - mean)[0] == pytest.approx(2 * np.sqrt(20 / 3) / 2) and (
        mean - low
    ) == pytest.approx(high - mean)


def test_more_runs_make_only_one_of_them_narrower():
    x = np.random.default_rng(1).normal(size=(4000, 3))
    few, many = x[:40], x
    width = lambda r, kind: np.mean(band(r, kind)[2] - band(r, kind)[1])
    assert width(many, "spread") == pytest.approx(width(few, "spread"), rel=0.25)
    assert width(few, "mean") / width(many, "mean") == pytest.approx(10, rel=0.25)


def test_runs_that_agree_have_no_band():
    mean, low, high = band(np.ones((5, 4)), "mean")
    assert low.tolist() == high.tolist() == mean.tolist() == [1] * 4


def test_the_line_and_the_band_are_drawn(ax):
    x = np.array([2.0, 5.0])
    draw_band(ax, x, RUNS, "spread")
    mean, low, high = band(RUNS, "spread")
    assert (
        len(ax.lines) == 1
        and ax.lines[0].get_ydata().tolist() == mean.tolist()
        and ax.lines[0].get_xdata().tolist() == [2, 5]
    )
    corners = ax.collections[0].get_paths()[0].vertices
    for point in [*zip(x, low), *zip(x, high)]:
        assert np.isclose(corners, point).all(axis=1).any()


def test_the_legend_says_what_the_band_is(ax):
    draw_band(ax, np.arange(2), RUNS, "spread")
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["runs: mean ± 1 std"]
    ax.clear()
    draw_band(ax, np.arange(2), RUNS, "mean")
    assert [t.get_text() for t in ax.get_legend().get_texts()] == [
        "mean ± 2 std errors"
    ]
    assert ax.collections[0].get_alpha() == 0.25

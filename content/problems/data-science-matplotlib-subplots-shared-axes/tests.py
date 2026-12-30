import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
panels, indexed = mod.panels, mod.indexed


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


X = np.array([0, 1, 5])
SERIES = {
    "b": np.array([4, 5, 6]),
    "a": np.array([0.1, 0.3, 0.2]),
    "c": np.array([7, 7, 8]),
}


def test_one_panel_with_one_line_for_each_entry():
    fig, axes = panels(X, SERIES)
    assert len(axes) == 3 and fig.axes == list(axes)
    for ax, values in zip(axes, SERIES.values(), strict=True):
        assert len(ax.lines) == 1 and ax.lines[0].get_xdata().tolist() == [0, 1, 5]
        assert ax.lines[0].get_ydata().tolist() == values.tolist()


def test_the_panels_stand_from_top_to_bottom():
    fig, axes = panels(X, SERIES)
    assert [ax.get_ylabel() for ax in axes] == ["b", "a", "c"]
    heights = [ax.get_position().y0 for ax in axes]
    assert (
        heights == sorted(heights, reverse=True)
        and len({round(ax.get_position().x0, 6) for ax in axes}) == 1
    )


def test_all_panels_show_the_same_range():
    _, axes = panels(X, SERIES)
    axes[2].set_xlim(-3, 9)
    assert axes[0].get_xlim() == axes[1].get_xlim() == (-3, 9)


def test_each_quantity_keeps_its_own_scale():
    _, axes = panels(X, SERIES)
    assert axes[0].get_ylim()[0] > 3 and axes[1].get_ylim()[1] < 1


def test_only_the_lowest_panel_has_numbers():
    fig, axes = panels(X, SERIES)
    fig.canvas.draw()
    shown = [
        any(t.get_visible() and t.get_text() for t in ax.get_xticklabels())
        for ax in axes
    ]
    assert shown == [False, False, True]


def test_one_entry_makes_a_list_of_one():
    _, axes = panels(X, {"only": np.array([1, 2, 3])})
    assert len(axes) == 1 and axes[0].get_ylabel() == "only"


def test_percent_of_the_first_value():
    got = indexed({"x": np.array([80, 160, 90]), "y": np.array([-2.0, -1.0, 2.0])})
    assert (
        list(got) == ["x", "y"]
        and got["x"].tolist() == [100, 200, 112.5]
        and got["y"].tolist() == [100, 50, -100]
    )


def test_what_is_passed_in_stays():
    before = {k: v.copy() for k, v in SERIES.items()}
    indexed(SERIES)
    panels(X, SERIES)
    assert all(np.array_equal(before[k], SERIES[k]) for k in SERIES)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from _load import load_solution

mod = load_solution(__file__)
bars, exaggeration = mod.bars, mod.exaggeration


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close("all")


def names(ax):
    return [t.get_text() for t in ax.get_yticklabels()]


def test_the_largest_stands_at_the_top(ax):
    bars(ax, {"a": 5, "b": 9, "c": 1})
    assert names(ax) == ["c", "a", "b"] and [p.get_width() for p in ax.patches] == [
        1,
        5,
        9,
    ]


def test_equal_values_keep_their_order_from_the_top(ax):
    bars(ax, {"first": 4, "low": 2, "second": 4, "third": 4})
    assert names(ax) == ["low", "third", "second", "first"]


def test_bars_begin_at_zero(ax):
    bars(ax, {"a": 96.8, "b": 98.1})
    assert (
        all(p.get_x() == 0 for p in ax.patches)
        and ax.get_xlim()[0] <= 0
        and ax.get_xlim()[1] >= 98.1
    )


def test_negative_values_go_to_the_left(ax):
    bars(ax, {"gain": 3, "loss": -2, "none": 0})
    assert names(ax) == ["loss", "none", "gain"]
    low, high = ax.get_xlim()
    assert low <= -2 and high >= 3 and [p.get_width() for p in ax.patches] == [-2, 0, 3]


def test_the_numbers_stand_at_the_bars(ax):
    bars(ax, {"a": 1234.5, "b": 0.25, "c": 7.0})
    assert [t.get_text() for t in ax.texts] == ["0.25", "7", "1234.5"]


def test_the_axis_of_the_numbers_has_no_ticks(ax):
    bars(ax, {"a": 1, "b": 2})
    assert len(ax.get_xticks()) == 0


def test_an_axis_from_zero_does_not_exaggerate():
    assert exaggeration({"a": 3, "b": 7, "c": 5}, 0) == pytest.approx(1)


def test_a_cut_axis_exaggerates():
    # Drawn are 1 and 3, so three times as long. In truth it is 12 to 10.
    assert exaggeration({"a": 10, "b": 12}, 9) == pytest.approx(3 / 1.2)
    assert exaggeration({"a": 12, "x": 11, "b": 10}, 5) == pytest.approx(1.4 / 1.2)

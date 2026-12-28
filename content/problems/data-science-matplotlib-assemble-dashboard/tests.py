import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from _load import load_solution

small_multiples = load_solution(__file__).small_multiples


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


X = np.arange(3)


def some(n):
    return {f"s{i}": np.array([i, 10 * i, 5]) for i in range(n)}


def place(ax):
    at = ax.get_subplotspec()
    return at.rowspan.start, at.colspan.start


def test_the_grid_is_filled_row_by_row():
    fig, axes = small_multiples(X, some(5), 3)
    assert len(fig.axes) == 6 and list(axes) == ["s0", "s1", "s2", "s3", "s4"]
    assert [place(ax) for ax in axes.values()] == [
        (0, 0),
        (0, 1),
        (0, 2),
        (1, 0),
        (1, 1),
    ]


def test_axes_without_an_entry_are_invisible():
    fig, axes = small_multiples(X, some(5), 3)
    assert [ax.get_visible() for ax in fig.axes] == [True] * 5 + [False]
    fig, axes = small_multiples(X, some(6), 3)
    assert all(ax.get_visible() for ax in fig.axes) and len(fig.axes) == 6


def test_the_own_line_lies_above_the_others():
    _, axes = small_multiples(X, some(4), 2)
    for i, ax in enumerate(axes.values()):
        assert len(ax.lines) == 4 and ax.lines[-1].get_ydata().tolist() == [
            i,
            10 * i,
            5,
        ]
        assert [x.get_color() for x in ax.lines] == ["0.85"] * 3 + ["tab:blue"]


def test_the_others_are_in_their_order():
    _, axes = small_multiples(X, some(4), 2)
    assert [x.get_ydata()[0] for x in axes["s1"].lines] == [0, 2, 3, 1]


def test_all_have_the_same_limits():
    _, axes = small_multiples(X, some(4), 4)
    assert len({(ax.get_xlim(), ax.get_ylim()) for ax in axes.values()}) == 1
    axes["s2"].set_ylim(-5, 77)
    assert axes["s0"].get_ylim() == (-5, 77)


def test_each_picture_has_its_name():
    _, axes = small_multiples(X, some(3), 2)
    assert [ax.get_title() for ax in axes.values()] == ["s0", "s1", "s2"]


def test_fewer_entries_than_columns():
    fig, axes = small_multiples(X, some(1), 3)
    assert (
        len(fig.axes) == 3
        and [ax.get_visible() for ax in fig.axes] == [True, False, False]
        and len(axes["s0"].lines) == 1
    )

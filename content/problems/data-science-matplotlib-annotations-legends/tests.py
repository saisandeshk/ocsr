import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
apart, tell = mod.apart, mod.tell


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close("all")


def test_places_that_are_far_enough_stay():
    assert apart(np.array([1.0, 5.0, 3.0]), 2).tolist() == [1, 5, 3]


def test_close_ones_are_moved_up():
    assert apart(np.array([1.0, 1.5]), 1).tolist() == [1, 2] and apart(
        np.array([1.5, 1.0]), 1
    ).tolist() == [2, 1]


def test_one_shift_can_cause_the_next():
    assert apart(np.array([0.0, 0.1, 1.5, 9.0]), 1).tolist() == [0, 1, 2, 9]


def test_equal_places_keep_the_order_of_the_array():
    assert apart(np.array([4.0, 4.0, 4.0]), 0.5).tolist() == [4, 4.5, 5]


def test_many_places_are_apart_and_keep_their_order():
    rng = np.random.default_rng(1)
    for _ in range(20):
        p = rng.uniform(0, 10, 12)
        before = p.copy()
        q = apart(p, 0.7)
        order = np.argsort(p)
        assert (
            (np.diff(q[order]) >= 0.7 - 1e-9).all()
            and (q >= p).all()
            and np.array_equal(p, before)
        )


def test_one_line_is_colored_and_the_others_are_gray(ax):
    tell(
        ax,
        np.arange(3),
        {"a": np.array([1, 2, 3]), "b": np.array([9, 8, 7]), "c": np.array([4, 4, 5])},
        "b",
        "t",
        0.1,
    )
    assert [x.get_color() for x in ax.lines] == ["0.7", "tab:orange", "0.7"]
    assert ax.lines[1].get_ydata().tolist() == [9, 8, 7] and ax.lines[
        1
    ].get_xdata().tolist() == [0, 1, 2]


def test_names_stand_at_the_ends_in_the_color_of_their_line(ax):
    tell(
        ax,
        np.array([10, 30]),
        {"a": np.array([1, 2]), "b": np.array([9, 6])},
        "a",
        "t",
        1,
    )
    assert [(t.get_text(), t.get_position(), t.get_color()) for t in ax.texts] == [
        ("a", (30, 2), "tab:orange"),
        ("b", (30, 6), "0.7"),
    ]


def test_names_that_would_collide_are_moved(ax):
    tell(
        ax,
        np.array([0, 1]),
        {"a": np.array([1, 5]), "b": np.array([3, 5])},
        "a",
        "t",
        2,
    )
    assert [t.get_position()[1] for t in ax.texts] == [5, 7] and ax.lines[
        1
    ].get_ydata()[-1] == 5


def test_the_title_stands_on_the_left_and_there_is_no_legend(ax):
    tell(ax, np.array([0, 1]), {"a": np.array([1, 5])}, "a", "It rises", 1)
    assert (
        ax.get_title(loc="left") == "It rises"
        and ax.get_title() == ""
        and ax.get_legend() is None
    )

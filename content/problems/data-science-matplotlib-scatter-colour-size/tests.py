import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import LogNorm

from _load import load_solution

mod = load_solution(__file__)
count_boxes, heat = mod.count_boxes, mod.heat


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close("all")


# Three points at the lower right, one at the upper left.
X, Y = np.array([9.0, 9.5, 10.0, 0.0]), np.array([0.0, 0.5, 0.2, 4.0])


def test_rows_go_along_y_and_columns_along_x():
    x_edges, y_edges, counts = count_boxes(X, Y, 2)
    assert (
        x_edges.tolist() == [0, 5, 10]
        and y_edges.tolist() == [0, 2, 4]
        and counts.tolist() == [[0, 3], [1, 0]]
    )


def test_every_point_is_counted_once():
    rng = np.random.default_rng(1)
    x, y = rng.normal(size=5000), rng.uniform(size=5000)
    x_edges, y_edges, counts = count_boxes(x, y, 17)
    assert (
        counts.shape == (17, 17)
        and counts.sum() == 5000
        and x_edges.shape == y_edges.shape == (18,)
    )
    assert (x_edges[0], x_edges[-1], y_edges[0], y_edges[-1]) == (
        x.min(),
        x.max(),
        y.min(),
        y.max(),
    )


def test_counts_agree_with_a_loop():
    rng = np.random.default_rng(2)
    x, y = rng.normal(size=300), rng.normal(size=300)
    x_edges, y_edges, counts = count_boxes(x, y, 5)
    for i in range(5):
        for j in range(5):
            inside = (
                (x >= x_edges[j])
                & (x < x_edges[j + 1] + (j == 4))
                & (y >= y_edges[i])
                & (y < y_edges[i + 1] + (i == 4))
            )
            assert counts[i, j] == inside.sum()


def test_the_picture_stands_the_right_way(ax):
    mesh = heat(ax, X, Y, 2)
    shown = np.ma.asarray(mesh.get_array()).reshape(2, 2)
    assert mesh in ax.collections and shown[0, 1] == 3 and shown[1, 0] == 1


def test_empty_boxes_have_no_color(ax):
    shown = np.ma.asarray(heat(ax, X, Y, 2).get_array()).reshape(2, 2)
    assert np.ma.getmaskarray(shown).tolist() == [[True, False], [False, True]]


def test_the_colors_follow_the_logarithm(ax):
    mesh = heat(ax, X, Y, 2)
    assert isinstance(mesh.norm, LogNorm)


def test_the_boxes_cover_the_data(ax):
    heat(ax, X, Y, 4)
    assert ax.get_xlim()[0] <= 0 and ax.get_xlim()[1] >= 10 and ax.get_ylim()[1] >= 4

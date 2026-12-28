import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from _load import load_solution

compare = load_solution(__file__).compare


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close("all")


def test_the_boxes_cover_all_groups_together(ax):
    edges, _ = compare(
        ax, {"a": np.array([2.0, 3.0]), "b": np.array([0.0, 1.0, 8.0])}, 4
    )
    assert edges.tolist() == [0, 2, 4, 6, 8]


def test_heights_of_a_small_example(ax):
    # Boxes of width 2. Of the first group, a quarter and three quarters.
    # Of the second, all in the last one.
    _, h = compare(ax, {"a": np.array([0.0, 2.0, 3.0, 3.5]), "b": np.array([4.0])}, 2)
    assert h["a"].tolist() == [0.125, 0.375] and h["b"].tolist() == [0, 0.5]


def test_every_group_has_the_area_one(ax):
    rng = np.random.default_rng(1)
    edges, h = compare(
        ax, {"many": rng.normal(size=9000), "few": rng.normal(3, 0.1, size=7)}, 25
    )
    assert [np.sum(v * np.diff(edges)) for v in h.values()] == pytest.approx([1, 1])


def test_the_size_of_a_group_does_not_change_its_shape(ax):
    x, y = np.random.default_rng(2).uniform(size=(2, 50))
    _, once = compare(ax, {"x": x, "y": y}, 5)
    _, often = compare(ax, {"x": np.tile(x, 40), "y": y}, 5)
    assert often["x"] == pytest.approx(once["x"])


def test_the_drawing_shows_the_heights(ax):
    edges, h = compare(
        ax, {"p": np.array([0.0, 1.0, 1.0]), "q": np.array([2.0, 0.5])}, 4
    )
    assert len(ax.patches) == 2
    for patch, values in zip(ax.patches, h.values(), strict=True):
        assert np.allclose(patch.get_data().values, values) and np.allclose(
            patch.get_data().edges, edges
        )


def test_labels_say_how_many_there_are(ax):
    compare(ax, {"good": np.linspace(0, 1, 12_345), "bad": np.array([0.5])}, 3)
    assert [t.get_text() for t in ax.get_legend().get_texts()] == [
        "good (12,345)",
        "bad (1)",
    ]


def test_the_largest_value_is_in_the_last_box(ax):
    _, h = compare(ax, {"a": np.array([0.0, 10.0, 10.0, 10.0])}, 5)
    assert h["a"].tolist() == [0.125, 0, 0, 0, 0.375]

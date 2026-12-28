import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
chain, heat_map = mod.chain, mod.heat_map


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close("all")


def matrix(d, **pairs):
    """Ones on the diagonal, and values such as _02=0.5 for the pair 0 and 2."""
    C = np.eye(d)
    for k, v in pairs.items():
        i, j = int(k[1]), int(k[2])
        C[i, j] = C[j, i] = v
    return C


def test_the_most_similar_one_follows():
    assert chain(matrix(4, _02=0.9, _21=0.8, _13=0.7, _01=0.5, _03=0.6)).tolist() == [
        0,
        2,
        1,
        3,
    ]


def test_the_sign_does_not_matter():
    assert chain(matrix(3, _01=0.4, _02=-0.9, _12=0.1)).tolist() == [0, 2, 1]


def test_the_last_one_decides_and_not_the_first():
    # From 0 to 3, and then what is close to 3, although 1 is closer to 0.
    assert chain(matrix(4, _03=0.9, _01=0.8, _32=0.3, _31=0.2)).tolist() == [0, 3, 2, 1]


def test_equal_ones_take_the_smallest_number():
    assert chain(np.eye(4)).tolist() == [0, 1, 2, 3] and chain(
        np.ones((3, 3))
    ).tolist() == [0, 1, 2]
    assert chain(np.eye(1)).tolist() == [0]


def test_every_column_is_there_once():
    C = np.corrcoef(np.random.default_rng(1).normal(size=(30, 50)))
    before = C.copy()
    assert sorted(chain(C).tolist()) == list(range(30)) and np.array_equal(C, before)


def test_rows_and_columns_are_both_arranged(ax):
    C = matrix(4, _02=0.9, _21=-0.8, _13=0.7)
    image = heat_map(ax, C, list("abcd"))
    shown = np.asarray(image.get_array())
    assert image in ax.images and np.array_equal(
        shown, C[[0, 2, 1, 3]][:, [0, 2, 1, 3]]
    )


def test_names_follow_the_order(ax):
    heat_map(ax, matrix(3, _02=0.9, _21=0.5), ["a", "b", "c"])
    for labels, places in (
        (ax.get_xticklabels(), ax.get_xticks()),
        (ax.get_yticklabels(), ax.get_yticks()),
    ):
        assert [t.get_text() for t in labels] == ["a", "c", "b"] and list(places) == [
            0,
            1,
            2,
        ]


def test_white_is_zero_whatever_the_numbers_are(ax):
    image = heat_map(ax, matrix(3, _01=0.9, _02=0.8, _12=0.7), list("abc"))
    assert image.get_clim() == (-1, 1) and image.get_cmap().name == "RdBu_r"
    assert (
        image.to_rgba(0.0)[:3] == pytest.approx((0.97, 0.97, 0.97), abs=0.01)
        and ax.get_ylim()[0] > ax.get_ylim()[1]
    )

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
cutmix_box = _module.cutmix_box
cutmix = _module.cutmix
adjusted_lambda = _module.adjusted_lambda


def test_a_quarter_of_the_area_has_half_of_the_sides():
    assert cutmix_box(8, 8, 0.75, 4, 4) == (2, 6, 2, 6)


def test_the_piece_has_the_proportions_of_the_image():
    assert cutmix_box(8, 16, 0.75, 4, 8) == (2, 6, 4, 12)


def test_what_sticks_out_is_cut_off():
    assert cutmix_box(8, 8, 0.75, 0, 0) == (0, 2, 0, 2) and cutmix_box(
        8, 8, 0.75, 7, 4
    ) == (5, 8, 2, 6)


def test_the_two_ends_of_lambda():
    y1, y2, x1, x2 = cutmix_box(8, 8, 1.0, 3, 3)
    assert y1 == y2 and x1 == x2 and adjusted_lambda((y1, y2, x1, x2), 8, 8) == 1.0
    assert (
        cutmix_box(8, 8, 0.0, 4, 4) == (0, 8, 0, 8)
        and adjusted_lambda((0, 8, 0, 8), 8, 8) == 0.0
    )


def test_the_numbers_are_plain_whole_numbers():
    assert all(type(n) is int for n in cutmix_box(9, 7, 0.4, 5, 2))


def test_only_the_piece_comes_from_the_other_image():
    a, b = np.zeros((5, 6)), np.arange(30.0).reshape(5, 6)
    got = cutmix(a, b, (1, 3, 2, 6))
    want = np.zeros((5, 6))
    want[1:3, 2:6] = b[1:3, 2:6]
    assert np.array_equal(got, want)


def test_a_color_image():
    a, b = np.zeros((4, 4, 3)), np.ones((4, 4, 3))
    got = cutmix(a, b, (0, 2, 0, 1))
    assert (
        got.sum() == 6
        and got[1, 0].tolist() == [1, 1, 1]
        and got[0, 1].tolist() == [0, 0, 0]
    )


def test_the_label_says_what_is_really_there():
    rng = np.random.default_rng(0)
    a, b = np.zeros((13, 17)), np.ones((13, 17))
    for _ in range(200):
        box = cutmix_box(
            13, 17, rng.random(), int(rng.integers(13)), int(rng.integers(17))
        )
        assert np.isclose(adjusted_lambda(box, 13, 17), 1 - cutmix(a, b, box).mean())


def test_the_images_are_left_as_they_were():
    a, b = np.zeros((4, 4)), np.ones((4, 4))
    cutmix(a, b, (0, 4, 0, 4))
    assert (a == 0).all() and (b == 1).all()

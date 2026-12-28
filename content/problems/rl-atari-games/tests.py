import numpy as np

from _load import load_solution

mod = load_solution(__file__)
gray, shrink, Eyes = mod.gray, mod.shrink, mod.Eyes


def flat(r, g=None, b=None, shape=(4, 4)):
    return np.full(
        (*shape, 3), [r, r if g is None else g, r if b is None else b], np.uint8
    )


def test_colors_count_as_the_eye_sees_them():
    frame = np.array(
        [[[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 255]]], np.uint8
    )
    got = gray(frame)
    assert got.tolist() == [[76, 150, 29, 255]] and got.dtype == np.uint8


def test_blocks_become_their_mean():
    image = np.array([[0, 10, 200, 200], [20, 31, 200, 255]], np.uint8)
    got = shrink(image, 2)
    # 15.25 and 213.75.
    assert (
        got.tolist() == [[15, 214]]
        and got.dtype == np.uint8
        and shrink(image, 1).tolist() == image.tolist()
    )


def test_blocks_are_not_mixed_up():
    image = np.arange(24, dtype=np.uint8).reshape(4, 6)
    want = [
        [round(image[i : i + 2, j : j + 2].mean()) for j in (0, 2, 4)] for i in (0, 2)
    ]
    assert shrink(image, 2).tolist() == want


def test_a_new_game_fills_the_memory():
    got = Eyes(4, 2).start(flat(100))
    assert got.shape == (4, 2, 2) and (got == 100).all() and got.dtype == np.uint8


def test_the_oldest_picture_goes():
    eyes = Eyes(3, 2)
    eyes.start(flat(10))
    eyes.see(flat(20), flat(20))
    got = eyes.see(flat(30), flat(30))
    assert got[:, 0, 0].tolist() == [10, 20, 30]
    assert eyes.see(flat(40), flat(40))[:, 1, 1].tolist() == [20, 30, 40]


def test_what_was_drawn_in_one_of_two_is_there():
    a, b = flat(0), flat(0)
    a[0, 0] = 200
    b[3, 3] = 100
    eyes = Eyes(1, 1)
    eyes.start(flat(0))
    got = eyes.see(a, b)[0]
    assert got[0, 0] == 200 and got[3, 3] == 100 and got.sum() == 300


def test_the_larger_value_counts_for_each_color():
    eyes = Eyes(1, 1)
    eyes.start(flat(0))
    assert (eyes.see(flat(255, 0, 0), flat(0, 255, 0)) == gray(flat(255, 255, 0))).all()


def test_a_game_that_starts_anew_forgets_and_old_results_stay():
    eyes = Eyes(2, 1)
    first = eyes.start(flat(50))
    eyes.see(flat(60), flat(60))
    again = eyes.start(flat(5))
    assert (first == 50).all() and (again == 5).all()

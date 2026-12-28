import numpy as np
from solution import scores, turn_2d

rng = np.random.default_rng(0)


def turned(pair, angle):
    c, s = np.cos(angle), np.sin(angle)
    return [pair[0] * c - pair[1] * s, pair[0] * s + pair[1] * c]


def test_the_corner_stays_as_it_is():
    x = rng.normal(size=(1, 8))
    np.testing.assert_allclose(turn_2d(x, np.array([0]), np.array([0])), x)


def test_the_first_half_follows_the_row_and_the_second_the_column():
    x = np.array([[1.0, 2.0, 3.0, 4.0]])
    got = turn_2d(x, np.array([2]), np.array([5]))[0]
    np.testing.assert_allclose(got, [*turned([1, 2], 2), *turned([3, 4], 5)])


def test_each_half_has_the_speeds_of_a_text_of_its_length():
    x = rng.normal(size=(1, 8))
    got = turn_2d(x, np.array([3]), np.array([7]))[0]
    # With 4 numbers for each half, the second pair is a hundred times slower
    want = [
        turned(x[0, 0:2], 3),
        turned(x[0, 2:4], 0.03),
        turned(x[0, 4:6], 7),
        turned(x[0, 6:8], 0.07),
    ]
    np.testing.assert_allclose(got, np.concatenate(want))


def test_the_score_depends_only_on_the_distance():
    q, k = np.tile(rng.normal(size=8), (4, 1)), np.tile(rng.normal(size=8), (4, 1))
    # 0 to 1 is the same step as 2 to 3: two rows down, one column to the left
    rows, columns = np.array([0, 2, 11, 13]), np.array([4, 3, 9, 8])
    s = scores(q, k, rows, columns)
    np.testing.assert_allclose(s[0, 1], s[2, 3])
    np.testing.assert_allclose(s[1, 0], s[3, 2])
    np.testing.assert_allclose(np.diag(s), s[0, 0])


def test_a_step_down_is_not_a_step_to_the_right():
    q, k = np.tile(rng.normal(size=8), (3, 1)), np.tile(rng.normal(size=8), (3, 1))
    s = scores(q, k, np.array([0, 1, 0]), np.array([0, 0, 1]))
    assert abs(s[0, 1] - s[0, 2]) > 1e-3


def test_rows_are_queries_and_columns_are_keys():
    q, k = rng.normal(size=(5, 4)), rng.normal(size=(5, 4))
    rows, columns = np.array([0, 1, 2, 0, 3]), np.array([1, 1, 0, 2, 3])
    s = scores(q, k, rows, columns)
    assert s.shape == (5, 5)
    a, b = turn_2d(q, rows, columns)[1], turn_2d(k, rows, columns)[4]
    np.testing.assert_allclose(s[1, 4], a @ b)


def test_the_order_of_the_patches_does_not_matter():
    x, rows, columns = (
        rng.normal(size=(6, 8)),
        rng.integers(0, 9, size=6),
        rng.integers(0, 9, size=6),
    )
    order = np.array([3, 5, 0, 1, 4, 2])
    np.testing.assert_allclose(
        turn_2d(x[order], rows[order], columns[order]), turn_2d(x, rows, columns)[order]
    )


def test_the_vectors_are_not_changed():
    x = rng.normal(size=(2, 4))
    before = x.copy()
    turn_2d(x, np.array([1, 2]), np.array([3, 4]))
    np.testing.assert_array_equal(x, before)

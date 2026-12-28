import numpy as np
import solution
from solution import grid_product, received, tiles, whole

rng = np.random.default_rng(0)


def test_a_matrix_is_cut_into_rows_and_columns():
    grid = tiles(np.arange(24).reshape(4, 6), 2)
    np.testing.assert_array_equal(grid[0][1], [[3, 4, 5], [9, 10, 11]])
    np.testing.assert_array_equal(grid[1][0], [[12, 13, 14], [18, 19, 20]])


def test_the_tiles_make_the_whole_again():
    M = rng.normal(size=(6, 9))
    np.testing.assert_array_equal(whole(tiles(M, 3)), M)
    grid = [
        [np.ones((1, 2)), np.zeros((1, 1))],
        [np.zeros((2, 2)), np.ones((2, 1))],
        [np.ones((1, 2)), np.ones((1, 1))],
    ]
    assert whole(grid).shape == (4, 3)


def test_the_product_agrees_with_the_ordinary_one():
    for q, (m, n, p) in (
        (1, (2, 3, 4)),
        (2, (4, 6, 2)),
        (3, (3, 6, 9)),
        (4, (8, 4, 12)),
    ):
        A, B = rng.normal(size=(m, n)), rng.normal(size=(n, p))
        C = grid_product(tiles(A, q), tiles(B, q))
        assert len(C) == len(C[0]) == q
        np.testing.assert_allclose(whole(C), A @ B)


def test_tiles_only_travel_in_the_rounds(monkeypatch):
    sent, row, column = [], solution.send_row, solution.send_column
    monkeypatch.setattr(
        solution, "send_row", lambda A, k: sent.append(("row", k)) or row(A, k)
    )
    monkeypatch.setattr(
        solution, "send_column", lambda B, k: sent.append(("column", k)) or column(B, k)
    )
    A, B = rng.normal(size=(2, 6, 6))
    grid_product(tiles(A, 3), tiles(B, 3))
    assert sorted(sent) == [(way, k) for way in ("column", "row") for k in range(3)]


def test_every_card_uses_what_has_arrived(monkeypatch):
    # If the tiles of A arrive as zeros, the product has to be zero
    monkeypatch.setattr(
        solution, "send_row", lambda A, k: [[0 * tile for tile in row] for row in A]
    )
    C = grid_product(tiles(np.ones((4, 4)), 2), tiles(np.ones((4, 4)), 2))
    assert not whole(C).any()


def test_what_a_card_receives():
    # Three tiles of 2 by 3 and three of 3 by 5
    assert received(8, 12, 20, 4) == 3 * (6 + 15)
    assert received(8, 12, 20, 1) == 0


def test_four_times_the_cards_receive_about_half():
    n = 2**12
    assert 0.5 <= received(n, n, n, 32) / received(n, n, n, 16) < 0.53


def test_the_matrices_are_not_changed():
    A, B = tiles(np.ones((4, 4)), 2), tiles(np.ones((4, 4)), 2)
    grid_product(A, B)
    assert (whole(A) == 1).all() and (whole(B) == 1).all()

from collections import Counter

from _load import load_solution

mod = load_solution(__file__)
cover = mod.cover


def check(n, hole):
    """Looks at every piece and counts every square."""
    pieces = cover(n, hole)
    for piece in pieces:
        assert len(piece) == 3 == len(set(piece)), piece
        rows, columns = {r for r, _ in piece}, {c for _, c in piece}
        # Three different squares in a block of 2 by 2 are an L.
        assert max(rows) - min(rows) == 1 == max(columns) - min(columns), piece
    count = Counter(tuple(square) for piece in pieces for square in piece)
    want = {(r, c) for r in range(2**n) for c in range(2**n)} - {hole}
    assert set(count) == want, "a square is not covered, or lies outside"
    assert set(count.values()) <= {1}, "two pieces lie on the same square"
    return pieces


def test_a_board_that_is_all_hole():
    assert cover(0, (0, 0)) == []


def test_two_by_two_is_one_piece():
    for hole in ((0, 0), (0, 1), (1, 0), (1, 1)):
        assert len(check(1, hole)) == 1


def test_four_by_four_with_every_hole():
    for r in range(4):
        for c in range(4):
            assert len(check(2, (r, c))) == 5


def test_eight_by_eight_with_every_hole():
    for r in range(8):
        for c in range(8):
            assert len(check(3, (r, c))) == 21


def test_holes_at_the_corners_and_at_the_center():
    for hole in ((0, 0), (0, 31), (31, 0), (31, 31), (15, 15), (15, 16), (16, 15)):
        check(5, hole)


def test_a_board_with_many_squares():
    assert len(check(8, (137, 42))) == (4**8 - 1) // 3

import inspect
import itertools

from _load import load_solution

mod = load_solution(__file__)
halves = mod.halves
misses = load_solution("mlc-loop-tiling-interchange").misses


def trace(places, rows, cols):
    for i, j in places:
        yield i * cols + j
        yield rows * cols + j * rows + i


def test_a_square_of_two_goes_row_by_row():
    assert list(halves(2, 2)) == [(0, 0), (0, 1), (1, 0), (1, 1)]


def test_the_longer_side_is_cut():
    # Three columns: the first one alone, then the other two,
    # whose rows are cut before their columns.
    assert list(halves(2, 3)) == [(0, 0), (1, 0), (0, 1), (0, 2), (1, 1), (1, 2)]
    assert list(halves(3, 1)) == [(0, 0), (1, 0), (2, 0)]


def test_the_upper_left_quarter_is_finished_first():
    places = list(halves(8, 8))
    assert set(places[:16]) == set(itertools.product(range(4), range(4)))
    assert set(places[16:32]) == set(itertools.product(range(4), range(4, 8)))


def test_every_place_comes_once():
    for rows, cols in ((1, 1), (5, 7), (7, 5), (1, 9), (16, 3)):
        places = list(halves(rows, cols))
        assert len(places) == rows * cols and set(places) == set(
            itertools.product(range(rows), range(cols))
        )


def test_an_empty_table_has_no_places():
    assert list(halves(0, 5)) == [] and list(halves(5, 0)) == []


def test_it_yields_one_place_at_a_time():
    assert inspect.isgenerator(halves(1000, 1000))
    assert list(itertools.islice(halves(1 << 20, 1 << 20), 3)) == [
        (0, 0),
        (0, 1),
        (1, 0),
    ]


def test_a_very_long_row_works():
    assert sum(j for _, j in halves(1, 100_000)) == 99_999 * 50_000


def test_it_is_as_good_as_possible_in_every_cache():
    # 64 by 64 numbers, 8 in a line: 1,024 lines in both matrices,
    # and each has to be fetched once.
    for lines in (16, 32, 64, 128):
        assert misses(trace(halves(64, 64), 64, 64), lines, 8) == 1024
    assert misses(trace(halves(64, 64), 64, 64), 8, 8) < 2048

from collections import Counter
from itertools import product

from _load import load_solution

_module = load_solution(__file__)
grid_for = _module.grid_for
idle_threads = _module.idle_threads
owner = _module.owner


def test_one_axis_that_divides_evenly():
    assert grid_for((1024,), (256,)) == (4,)
    assert idle_threads((1024,), (256,)) == 0


def test_a_rest_needs_one_more_block():
    assert grid_for((1025,), (256,)) == (5,)
    assert idle_threads((1025,), (256,)) == 255


def test_each_axis_is_rounded_on_its_own():
    # 3 blocks for 10 columns, 2 for 4 rows: 6 blocks of 12 threads for 40 elements.
    assert grid_for((10, 4), (4, 3)) == (3, 2)
    assert idle_threads((10, 4), (4, 3)) == 32


def test_three_axes_and_data_smaller_than_a_block():
    assert grid_for((5, 1, 9), (8, 2, 4)) == (1, 1, 3)
    assert idle_threads((5, 1, 9), (8, 2, 4)) == 3 * 64 - 45


def test_the_owner_of_an_element():
    assert owner((389,), (128,)) == ((3,), (5,))
    assert owner((0, 11), (4, 3)) == ((0, 3), (0, 2))


def test_the_axes_are_not_swapped():
    assert owner((7, 2), (4, 3)) == ((1, 0), (3, 2))


def test_every_element_has_exactly_one_thread():
    shape, block = (10, 7), (4, 3)
    grid, seen, idle = grid_for(shape, block), Counter(), 0
    for bx, by, tx, ty in product(
        range(grid[0]), range(grid[1]), range(block[0]), range(block[1])
    ):
        x, y = bx * block[0] + tx, by * block[1] + ty
        if x < shape[0] and y < shape[1]:
            seen[x, y] += 1
            assert owner((x, y), block) == ((bx, by), (tx, ty))
        else:
            idle += 1
    assert (
        len(seen) == 70
        and set(seen.values()) == {1}
        and idle == idle_threads(shape, block)
    )


def test_very_large_sizes_stay_exact():
    n = 2**60 + 1
    assert grid_for((n,), (256,)) == (2**52 + 1,)
    assert idle_threads((n,), (256,)) == 255
    assert owner((n,), (256,)) == ((2**52,), (1,))


def test_the_results_are_tuples_of_whole_numbers():
    grid = grid_for((9, 9), (2, 2))
    assert type(grid) is tuple and all(type(g) is int for g in grid)
    assert type(idle_threads((9, 9), (2, 2))) is int

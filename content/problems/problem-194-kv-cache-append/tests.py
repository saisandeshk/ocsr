import numpy as np
import pytest
from solution import GrowingCache


def test_rows_come_out_in_the_order_they_went_in():
    cache = GrowingCache(2)
    cache.append(np.array([[1.0, 2.0]]))
    rows = cache.append(np.array([[3.0, 4.0], [5.0, 6.0]]))
    np.testing.assert_array_equal(rows, [[1, 2], [3, 4], [5, 6]])
    assert len(cache) == 3


def test_the_room_doubles_only_when_it_is_needed():
    cache, rooms = GrowingCache(1, room=2), []
    for i in range(9):
        cache.append(np.full((1, 1), i))
        rooms.append(cache.room)
    assert rooms == [2, 2, 4, 4, 8, 8, 8, 8, 16]
    assert cache.copied == 2 + 4 + 8


def test_a_long_prompt_moves_the_memory_once():
    cache = GrowingCache(3, room=4)
    cache.append(np.ones((3, 3)))
    cache.append(np.zeros((60, 3)))
    assert cache.room == 64 and cache.copied == 3


def test_fewer_than_two_copies_for_each_row():
    cache = GrowingCache(1, room=1)
    for i in range(3000):
        rows = cache.append(np.full((1, 1), i))
    assert cache.copied < 2 * 3000
    np.testing.assert_array_equal(rows[:, 0], np.arange(3000))


def test_the_result_is_a_view_and_no_copy():
    cache = GrowingCache(2, room=8)
    first = cache.append(np.ones((2, 2)))
    second = cache.append(np.ones((1, 2)))
    assert np.shares_memory(first, second)


def test_cutting_takes_the_last_rows_back():
    cache = GrowingCache(1)
    cache.append(np.arange(4.0)[:, None])
    cache.cut(2)
    assert len(cache) == 2 and cache.room == 4
    np.testing.assert_array_equal(cache.append(np.array([[9.0]])).ravel(), [0, 1, 9])
    assert cache.copied == 0


def test_a_wrong_cut_changes_nothing():
    cache = GrowingCache(1)
    cache.append(np.ones((3, 1)))
    for length in (4, -1):
        with pytest.raises(ValueError):
            cache.cut(length)
    assert len(cache) == 3


def test_no_rows_change_nothing():
    cache = GrowingCache(2, room=1)
    assert cache.append(np.empty((0, 2))).shape == (0, 2)
    assert (len(cache), cache.room, cache.copied) == (0, 1, 0)


def test_the_cache_keeps_its_own_copy_of_new_rows():
    cache, row = GrowingCache(1), np.array([[1.0]])
    cache.append(row)
    row[0, 0] = 77
    assert cache.append(np.array([[2.0]])).ravel().tolist() == [1, 2]

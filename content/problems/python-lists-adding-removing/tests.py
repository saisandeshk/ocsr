import pytest

from _load import load_solution

mod = load_solution(__file__)
drop, expire = mod.drop, mod.expire


def test_one_item_goes_and_the_order_stays():
    items = [5, 1, 8, 3]
    assert drop(items, lambda x: x == 1) == 1 and items == [5, 8, 3]


def test_neighbors_are_not_skipped():
    items = [0, 0, 4, 0, 0, 0, 7, 0]
    assert drop(items, lambda x: x == 0) == 6 and items == [4, 7]


def test_every_name_for_the_list_sees_it():
    items = [1, 2, 3, 4]
    same = items
    drop(items, lambda x: x % 2 == 0)
    assert same is items and same == [1, 3]


def test_all_or_none_go():
    items = [1, 2]
    assert drop(items, lambda x: False) == 0 and items == [1, 2]
    assert (
        drop(items, lambda x: True) == 2
        and items == []
        and drop(items, lambda x: True) == 0
    )


def test_each_item_is_asked_once_in_order():
    # Removes what was there before: the first of each stays.
    seen, asked = set(), []

    def again(x):
        asked.append(x)
        return x in seen or seen.add(x) is not None

    items = ["b", "a", "b", "b", "c", "a"]
    assert drop(items, again) == 3 and items == ["b", "a", "c"]
    assert asked == ["b", "a", "b", "b", "c", "a"]


def test_an_error_in_the_middle_leaves_the_list():
    items = [1, 2, "three", 4]
    with pytest.raises(TypeError):
        drop(items, lambda x: x < 3)
    assert items == [1, 2, "three", 4]


def test_the_equal_item_that_stays_is_the_right_one():
    # 1 and 1.0 are equal, and only the float goes.
    items = [1, 2, 1.0]
    drop(items, lambda x: type(x) is float)
    assert [type(x) for x in items] == [int, int]


def test_two_hundred_thousand_items():
    items = list(range(200_000))
    assert drop(items, lambda x: x % 2 == 0) == 100_000 and items == list(
        range(1, 200_000, 2)
    )


def test_sessions_that_are_over_go():
    sessions = {"ada": 10, "bob": 25, "cleo": 12, "dan": 3}
    same = sessions
    assert (
        expire(sessions, 12) == ["ada", "cleo", "dan"]
        and same == {"bob": 25}
        and same is sessions
    )


def test_no_session_is_over():
    sessions = {"ada": 10}
    assert (
        expire(sessions, 9.5) == [] and sessions == {"ada": 10} and expire({}, 1) == []
    )

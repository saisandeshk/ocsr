import pytest

from _load import load_solution

mod = load_solution(__file__)
split_end, page = mod.split_end, mod.page


def test_the_last_two_of_five():
    assert split_end([1, 2, 3, 4, 5], 2) == ([1, 2, 3], [4, 5])


def test_the_last_zero_are_none():
    assert split_end([1, 2, 3], 0) == ([1, 2, 3], []) and split_end([], 0) == ([], [])


def test_more_than_there_are_gives_all():
    for k in (3, 4, 5, 100):
        assert split_end([1, 2, 3], k) == ([], [1, 2, 3])


def test_a_number_below_zero_is_an_error():
    with pytest.raises(ValueError):
        split_end([1, 2, 3], -1)


def test_texts_and_tuples_keep_their_type():
    assert split_end("python", 2) == ("pyth", "on") and split_end((1, 2), 1) == (
        (1,),
        (2,),
    )
    assert split_end("ab", 0) == ("ab", "") and page("abcde", 2, 2) == "cd"


def test_all_pages_together_are_the_list():
    items = list(range(10))
    assert [page(items, n, 4) for n in (1, 2, 3)] == [
        [0, 1, 2, 3],
        [4, 5, 6, 7],
        [8, 9],
    ]


def test_there_is_no_page_after_a_full_last_one():
    assert page([1, 2, 3, 4], 2, 2) == [3, 4]
    for number in (3, 4):
        with pytest.raises(IndexError):
            page([1, 2, 3, 4], number, 2)


def test_pages_below_one_do_not_exist():
    for number in (0, -1, -2):
        with pytest.raises(IndexError):
            page([1, 2, 3, 4], number, 2)
        with pytest.raises(IndexError):
            page([], number, 2)


def test_the_first_page_of_nothing_is_empty():
    assert page([], 1, 5) == []
    with pytest.raises(IndexError):
        page([], 2, 5)

import itertools

from _load import load_solution

run = load_solution(__file__).run


def test_without_steps_the_whole_table_comes_out():
    assert run([5, 1, 3], []) == ([5, 1, 3], [3])


def test_a_filter_reads_everything_and_hands_on_less():
    assert run([5, 1, 3, 8], [("filter", lambda n: n > 2)]) == ([5, 3, 8], [4, 3])


def test_a_sort_keeps_equal_rows_in_their_order():
    rows = [("a", 2), ("b", 1), ("c", 2), ("d", 1)]
    assert run(rows, [("sort", lambda row: row[1])]) == (
        [("b", 1), ("d", 1), ("a", 2), ("c", 2)],
        [4, 4],
    )


def test_a_limit_asks_for_no_row_too_many():
    asked = []

    def table():
        for n in range(100):
            asked.append(n)
            yield n

    assert run(table(), [("limit", 3)]) == ([0, 1, 2], [3, 3])
    assert asked == [0, 1, 2], "the table was asked for more rows than the limit needs"


def test_a_limit_stops_the_steps_before_it():
    even, large = ("filter", lambda n: n % 2 == 0), ("filter", lambda n: n > 10)
    assert run(range(1000), [even, large, ("limit", 2)]) == ([12, 14], [15, 8, 2, 2])


def test_a_sort_reads_everything_but_hands_on_what_is_wanted():
    steps = [("filter", lambda n: n % 2), ("sort", lambda n: -n), ("limit", 2)]
    assert run(range(100), steps) == ([99, 97], [100, 50, 2, 2])


def test_a_limit_before_the_sort_is_another_question():
    assert run([4, 9, 1, 7], [("limit", 2), ("sort", lambda n: -n)]) == (
        [9, 4],
        [2, 2, 2],
    )


def test_a_limit_of_zero_reads_nothing():
    assert run([1, 2], [("limit", 0)]) == ([], [0, 0])
    assert run([1, 2], [("sort", lambda n: n), ("limit", 0)]) == ([], [0, 0, 0])


def test_a_limit_that_is_too_large_does_no_harm():
    assert run([1, 2], [("limit", 5), ("limit", 9)]) == ([1, 2], [2, 2, 2])


def test_a_table_without_end_can_be_asked():
    steps = [("filter", lambda n: n % 1000 == 999), ("limit", 3)]
    assert run(itertools.count(), steps) == ([999, 1999, 2999], [3000, 3, 3])

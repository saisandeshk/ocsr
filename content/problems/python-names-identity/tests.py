from _load import load_solution

_module = load_solution(__file__)
shared_rows = _module.shared_rows
independent = _module.independent


def test_one_row_in_three_places():
    assert shared_rows([[0] * 3] * 3) == [[0, 1, 2]]


def test_three_rows_that_are_only_equal():
    assert shared_rows([[0] * 3 for _ in range(3)]) == []


def test_groups_in_the_order_of_their_first_row():
    a, b, c = [1], [1], [2]
    assert shared_rows([c, b, a, b, c, [1], b]) == [[0, 4], [1, 3, 6]]


def test_an_empty_table_and_a_table_with_one_row():
    assert shared_rows([]) == [] and shared_rows([[1, 2]]) == []


def test_equal_empty_rows_are_not_the_same_row():
    assert shared_rows([[], []]) == []


def test_a_change_in_the_new_table_stays_in_its_row():
    table = [[0, 0]] * 2
    new = independent(table)
    new[0][1] = 5
    assert new == [[0, 5], [0, 0]] and table == [[0, 0], [0, 0]]
    assert shared_rows(new) == []


def test_a_change_in_the_old_table_does_not_reach_the_new_one():
    table = [[1, 2], [3, 4]]
    new = independent(table)
    table[0][0] = 99
    table.append([5, 6])
    assert new == [[1, 2], [3, 4]]


def test_the_old_table_keeps_its_shared_rows():
    table = [[7]] * 3
    independent(table)
    assert shared_rows(table) == [[0, 1, 2]] and len(table) == 3

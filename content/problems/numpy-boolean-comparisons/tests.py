import numpy as np

from _load import load_solution

_module = load_solution(__file__)
good_rows = _module.good_rows
share_of_gaps = _module.share_of_gaps

nan = np.nan
LOW, HIGH = np.array([-30.0, 0.0]), np.array([60.0, 100.0])


def test_every_number_has_to_be_within_its_limits():
    table = np.array([[20.0, 40.0], [70.0, 40.0], [20.0, -1.0], [70.0, 120.0]])
    assert good_rows(table, LOW, HIGH).tolist() == [True, False, False, False]


def test_each_column_has_limits_of_its_own():
    # 80 is too much for the first column and fine for the second.
    assert good_rows(np.array([[80.0, 50.0], [50.0, 80.0]]), LOW, HIGH).tolist() == [
        False,
        True,
    ]


def test_both_ends_are_included():
    assert good_rows(np.array([[-30.0, 0.0], [60.0, 100.0]]), LOW, HIGH).all()


def test_a_missing_number_spoils_its_row():
    table = np.array([[nan, 40.0], [20.0, nan], [nan, nan], [20.0, 40.0]])
    assert good_rows(table, LOW, HIGH).tolist() == [False, False, False, True]


def test_the_answer_is_a_mask_with_one_entry_for_each_row():
    got = good_rows(np.zeros((5, 2)), LOW, HIGH)
    assert got.shape == (5,) and got.dtype == bool


def test_as_many_rows_as_columns():
    table = np.array([[20.0, 200.0], [20.0, 50.0]])
    assert good_rows(table, LOW, HIGH).tolist() == [False, True]


def test_the_share_of_missing_numbers():
    table = np.array(
        [[1.0, nan, nan], [2.0, nan, 5.0], [3.0, nan, 5.0], [4.0, nan, 5.0]]
    )
    assert np.allclose(share_of_gaps(table), [0, 1, 0.25])


def test_infinity_is_not_missing_but_beyond_any_limit():
    table = np.array([[np.inf, 1.0], [-np.inf, 1.0]])
    assert not good_rows(table, LOW, HIGH).any() and np.allclose(
        share_of_gaps(table), 0
    )


def test_the_table_is_left_as_it_was():
    table = np.array([[1.0, nan]])
    good_rows(table, LOW, HIGH)
    share_of_gaps(table)
    assert table[0, 0] == 1.0 and np.isnan(table[0, 1])

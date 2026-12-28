def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["ref", "own_cents", "bank_cents"])


def test_the_three_kinds_of_difference(sql):
    sql.expect_rows(
        [("R2", 1200, 2100), ("R3", 800, None), ("R4", None, 650)], ordered=False
    )


def test_a_transfer_that_only_the_bank_knows(sql):
    more = sql.with_data("INSERT INTO bank VALUES ('R9', 0);")
    assert more.rows[-1] == ("R9", None, 0)


def test_a_transfer_that_only_you_know(sql):
    more = sql.with_data("INSERT INTO own VALUES ('R0', 0);")
    assert more.rows[0] == ("R0", 0, None)


def test_two_equal_lists_have_no_difference(sql):
    more = sql.with_data("DELETE FROM bank; INSERT INTO bank SELECT * FROM own;")
    assert more.rows == []


def test_the_rows_come_in_the_order_of_the_references(sql):
    more = sql.with_data(
        "INSERT INTO own VALUES ('A7', 1), ('S1', 2); INSERT INTO bank VALUES ('B2', 3), ('A7', 9), ('Q8', 4);"
    )
    assert [row[0] for row in more.rows] == ["A7", "B2", "Q8", "R2", "R3", "R4", "S1"]


def test_against_an_empty_list_everything_differs(sql):
    more = sql.with_data("DELETE FROM own;")
    more.expect_rows(
        [("R1", None, 5000), ("R2", None, 2100), ("R4", None, 650), ("R5", None, 300)]
    )

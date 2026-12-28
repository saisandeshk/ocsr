def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["series", "from_no", "to_no"])


def test_the_gaps_of_both_series(sql):
    sql.expect_rows([("A", 3, 4), ("A", 7, 8), ("B", 103, 103)], ordered=False)


def test_numbers_without_a_gap_give_no_rows(sql):
    more = sql.with_data(
        "DELETE FROM invoices; INSERT INTO invoices VALUES (1, 'A', 7), (2, 'A', 8), (3, 'A', 9), (4, 'B', 1);"
    )
    assert more.rows == []


def test_an_invoice_that_turns_up_makes_the_gap_smaller(sql):
    more = sql.with_data("INSERT INTO invoices VALUES (20, 'A', 3), (21, 'B', 103);")
    more.expect_rows([("A", 4, 4), ("A", 7, 8)])


def test_one_number_can_split_a_gap_in_two(sql):
    more = sql.with_data("INSERT INTO invoices VALUES (20, 'A', 20), (21, 'A', 15);")
    assert [row[1:] for row in more.rows if row[0] == "A"] == [
        (3, 4),
        (7, 8),
        (10, 14),
        (16, 19),
    ]


def test_the_series_do_not_know_each_other(sql):
    more = sql.with_data(
        "INSERT INTO invoices VALUES (20, 'C', 3), (21, 'C', 7), (22, 'B', 3);"
    )
    more.expect_rows(
        [("A", 3, 4), ("A", 7, 8), ("B", 4, 100), ("B", 103, 103), ("C", 4, 6)]
    )

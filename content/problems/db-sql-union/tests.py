def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["day", "payments", "cents"])


def test_each_day_has_one_row_with_all_payments(sql):
    sql.expect_rows(
        [
            ("2026-03-02", 5, 2710),
            ("2026-03-03", 3, 1630),
            ("2026-03-04", 1, 700),
            ("2026-03-05", 1, 640),
        ]
    )


def test_the_same_amount_twice_in_one_table_counts_twice(sql):
    twice = sql.with_data("DELETE FROM cards; DELETE FROM cash WHERE id NOT IN (1, 3);")
    assert twice.rows == [("2026-03-02", 2, 500)]


def test_the_same_payment_number_in_both_tables_is_two_payments(sql):
    same = sql.with_data(
        "DELETE FROM cash WHERE id > 1; DELETE FROM cards WHERE id > 1; UPDATE cards SET cents = 250;"
    )
    assert same.rows == [("2026-03-02", 2, 500)]


def test_one_table_can_be_empty(sql):
    only_cards = sql.with_data("DELETE FROM cash;")
    assert only_cards.rows == [
        ("2026-03-02", 2, 1730),
        ("2026-03-03", 2, 1310),
        ("2026-03-05", 1, 640),
    ]
    assert sql.with_data("DELETE FROM cash; DELETE FROM cards;").rows == []


def test_days_are_in_order_wherever_they_come_from(sql):
    more = "INSERT INTO cards VALUES (6, '2026-02-27', 10); INSERT INTO cash VALUES (6, '2026-03-09', 20);"
    days = [row[0] for row in sql.with_data(more).rows]
    assert days == [
        "2026-02-27",
        "2026-03-02",
        "2026-03-03",
        "2026-03-04",
        "2026-03-05",
        "2026-03-09",
    ]

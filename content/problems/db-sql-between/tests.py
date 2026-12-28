def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["id", "paid_at", "cents"])


def test_the_payments_of_march(sql):
    sql.expect_rows(
        [
            (2, "2026-03-01 00:00", 450),
            (3, "2026-03-17 12:05", 200),
            (4, "2026-03-30 23:59", 350),
            (5, "2026-03-31 08:15", 900),
            (6, "2026-03-31 23:59", 150),
        ],
        ordered=False,
    )


def test_every_hour_of_the_last_day_counts(sql):
    more = sql.with_data(
        "INSERT INTO payments VALUES (20, '2026-03-31 00:00', 1), (21, '2026-03-31 13:30', 1), (22, '2026-03-31 23:00', 1);"
    )
    assert {20, 21, 22} <= {row[0] for row in more.rows}


def test_midnight_belongs_to_the_day_that_begins(sql):
    more = sql.with_data(
        "INSERT INTO payments VALUES (20, '2026-04-01 00:00', 1), (21, '2026-04-01 00:01', 1);"
    )
    assert not {7, 20, 21} & {row[0] for row in more.rows}


def test_other_years_and_months_stay_out(sql):
    more = sql.with_data(
        "INSERT INTO payments VALUES (20, '2025-03-15 10:00', 1), (21, '2027-03-15 10:00', 1), (22, '2026-10-03 10:00', 1);"
    )
    assert {row[0] for row in more.rows} == {2, 3, 4, 5, 6}


def test_the_payments_come_in_the_order_of_time(sql):
    more = sql.with_data(
        "INSERT INTO payments VALUES (20, '2026-03-02 09:00', 1), (21, '2026-03-20 09:00', 1);"
    )
    assert [row[0] for row in more.rows] == [2, 20, 3, 21, 4, 5, 6]

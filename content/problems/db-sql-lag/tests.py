def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["meter", "day", "reading", "used"])


def test_the_use_between_two_readings(sql):
    sql.expect_rows(
        [
            ("M1", "2026-01-31", 1200, None),
            ("M1", "2026-02-28", 1290, 90),
            ("M1", "2026-03-31", 1350, 60),
            ("M2", "2026-01-31", 500, None),
            ("M2", "2026-03-31", 740, 240),
        ]
    )


def test_each_meter_begins_with_an_unknown(sql):
    more = sql.with_data(
        "INSERT INTO readings VALUES (20, 'M0', '2025-12-31', 7), (21, 'M9', '2026-05-31', 9);"
    )
    assert [row[3] for row in more.rows if row[0] in ("M0", "M9")] == [None, None]
    assert sum(row[3] is None for row in more.rows) == 4


def test_a_reading_that_is_entered_later_finds_its_place(sql):
    more = sql.with_data("INSERT INTO readings VALUES (30, 'M2', '2026-02-28', 610);")
    more.expect_rows(
        [
            ("M1", "2026-01-31", 1200, None),
            ("M1", "2026-02-28", 1290, 90),
            ("M1", "2026-03-31", 1350, 60),
            ("M2", "2026-01-31", 500, None),
            ("M2", "2026-02-28", 610, 110),
            ("M2", "2026-03-31", 740, 130),
        ]
    )


def test_a_month_without_any_use_is_a_zero(sql):
    more = sql.with_data("INSERT INTO readings VALUES (40, 'M1', '2026-04-30', 1350);")
    assert ("M1", "2026-04-30", 1350, 0) in more.rows

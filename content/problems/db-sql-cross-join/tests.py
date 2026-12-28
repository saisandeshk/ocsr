def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["day", "shift"])


def test_the_three_gaps_in_the_plan(sql):
    sql.expect_rows(
        [("2026-06-02", "early"), ("2026-06-03", "late"), ("2026-06-03", "night")],
        ordered=False,
    )


def test_a_day_without_any_entry_misses_every_shift(sql):
    more = sql.with_data("INSERT INTO days VALUES ('2026-06-04');")
    assert [row for row in more.rows if row[0] == "2026-06-04"] == [
        ("2026-06-04", "early"),
        ("2026-06-04", "late"),
        ("2026-06-04", "night"),
    ]


def test_a_new_shift_is_missing_on_every_day(sql):
    more = sql.with_data("INSERT INTO shifts VALUES ('dawn');")
    assert [row[0] for row in more.rows if row[1] == "dawn"] == [
        "2026-06-01",
        "2026-06-02",
        "2026-06-03",
    ]


def test_a_full_plan_has_no_gaps(sql):
    more = sql.with_data(
        "INSERT INTO plan VALUES (20, '2026-06-02', 'early', 'Ana'), (21, '2026-06-03', 'late', 'Ana'), (22, '2026-06-03', 'night', 'Ana');"
    )
    assert more.rows == []


def test_the_gaps_are_sorted_by_day_and_shift(sql):
    more = sql.with_data("DELETE FROM plan; INSERT INTO days VALUES ('2026-05-31');")
    want = [
        (f"2026-{day}", shift)
        for day in ("05-31", "06-01", "06-02", "06-03")
        for shift in ("early", "late", "night")
    ]
    more.expect_rows(want)

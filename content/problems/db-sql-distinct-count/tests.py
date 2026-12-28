def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["day", "visits", "visitors"])


def test_the_days_and_the_whole(sql):
    sql.expect_rows(
        [
            ("2026-07-01", 3, 2),
            ("2026-07-02", 2, 2),
            ("2026-07-03", 4, 3),
            ("all", 9, 4),
        ],
        ordered=False,
    )


def test_one_person_on_many_days_is_one_visitor(sql):
    more = sql.with_data(
        "DELETE FROM visits; INSERT INTO visits VALUES (1, '2026-07-01', 'A'), (2, '2026-07-02', 'A'), (3, '2026-07-03', 'A');"
    )
    more.expect_rows(
        [
            ("2026-07-01", 1, 1),
            ("2026-07-02", 1, 1),
            ("2026-07-03", 1, 1),
            ("all", 3, 1),
        ]
    )


def test_different_people_on_each_day_do_add_up(sql):
    more = sql.with_data(
        "DELETE FROM visits; INSERT INTO visits VALUES (1, '2026-07-01', 'A'), (2, '2026-07-02', 'B'), (3, '2026-07-02', 'C');"
    )
    more.expect_rows([("2026-07-01", 1, 1), ("2026-07-02", 2, 2), ("all", 3, 3)])


def test_the_days_come_in_order_and_the_whole_last(sql):
    more = sql.with_data(
        "INSERT INTO visits VALUES (20, '2026-12-31', 'A'), (21, '2026-01-01', 'Z');"
    )
    assert [row[0] for row in more.rows] == [
        "2026-01-01",
        "2026-07-01",
        "2026-07-02",
        "2026-07-03",
        "2026-12-31",
        "all",
    ]
    assert more.rows[-1] == ("all", 11, 5)

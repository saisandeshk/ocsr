def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["title", "due", "priority"])


def test_the_whole_list_in_order(sql):
    sql.expect_rows(
        [
            ("Renew the domain", "2026-04-01", 3),
            ("Call the landlord", "2026-04-03", 3),
            ("Send the invoice", "2026-04-03", 2),
            ("Return the books", "2026-04-03", 2),
            ("Learn Norwegian", None, 2),
            ("Tidy the archive", None, 1),
        ]
    )


def test_tasks_without_a_date_come_after_all_others(sql):
    more = sql.with_data(
        "INSERT INTO tasks VALUES (20, 'Someday', NULL, 99), (21, 'Far away', '2099-01-01', 1);"
    )
    assert [row[0] for row in more.rows][-4:] == [
        "Far away",
        "Someday",
        "Learn Norwegian",
        "Tidy the archive",
    ]


def test_the_date_counts_more_than_the_priority(sql):
    more = sql.with_data(
        "INSERT INTO tasks VALUES (20, 'Small but soon', '2026-03-30', 1);"
    )
    assert more.rows[0] == ("Small but soon", "2026-03-30", 1)


def test_equal_tasks_come_in_the_order_of_their_numbers(sql):
    more = sql.with_data(
        "DELETE FROM tasks; INSERT INTO tasks VALUES (7, 'c', '2026-05-01', 1), (3, 'z', '2026-05-01', 1), (5, 'a', '2026-05-01', 1), (9, 'b', NULL, 1), (8, 'y', NULL, 1);"
    )
    assert [row[0] for row in more.rows] == ["z", "a", "c", "y", "b"]

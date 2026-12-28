def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["title", "days"])


def test_the_four_late_books(sql):
    sql.expect_rows(
        [("Momo", 28), ("Walden", 5), ("Emma", 4), ("Faust", 3)], ordered=False
    )


def test_the_days_are_whole_numbers(sql):
    assert [type(row[1]) for row in sql.rows] == [int] * 4


def test_a_book_that_is_still_out_counts_until_today(sql):
    more = sql.with_data(
        "INSERT INTO loans VALUES (20, 'Kim', '2026-03-09', NULL), (21, 'Heidi', '2026-03-10', NULL), (22, 'Nana', '2025-03-10', NULL);"
    )
    late = dict(more.rows)
    assert late["Kim"] == 1 and late["Nana"] == 365 and "Heidi" not in late


def test_a_book_that_came_back_early_is_not_late(sql):
    more = sql.with_data(
        "INSERT INTO loans VALUES (20, 'Kim', '2026-02-20', '2026-02-01'), (21, 'Heidi', '2026-01-01', '2025-12-31');"
    )
    assert not {"Kim", "Heidi"} & {row[0] for row in more.rows}


def test_the_most_days_come_first_and_then_the_alphabet(sql):
    more = sql.with_data(
        "INSERT INTO loans VALUES (20, 'Zazie', '2026-01-01', '2026-01-05'), (21, 'Carrie', '2026-01-01', '2026-01-05');"
    )
    more.expect_rows(
        [
            ("Momo", 28),
            ("Walden", 5),
            ("Carrie", 4),
            ("Emma", 4),
            ("Zazie", 4),
            ("Faust", 3),
        ]
    )
